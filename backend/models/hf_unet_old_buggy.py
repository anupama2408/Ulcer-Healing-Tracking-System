"""
HF-UNet (High-order Focus U-Net) Model Architecture
Based on: https://github.com/wurenkai/HF-UNet-and-Autooral-dataset
Paper: "A high-order focus interaction model and oral ulcer dataset for oral ulcer segmentation"
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class GlobalLocalFilter(nn.Module):
    """Global-Local Filter for high-order focus interaction"""
    def __init__(self, dim, h=14, w=8):
        super().__init__()
        self.complex_weight = nn.Parameter(torch.randn(h, w, dim, 2, dtype=torch.float32) * 0.02)
        self.w = w
        self.h = h

    def forward(self, x, spatial_size=None):
        B, N, C = x.shape
        if spatial_size is None:
            a = b = int(N ** 0.5)
        else:
            a, b = spatial_size

        x = x.view(B, a, b, C)
        x = x.to(torch.float32)
        x = torch.fft.rfft2(x, dim=(1, 2), norm='ortho')
        weight = torch.view_as_complex(self.complex_weight)
        x = x * weight
        x = torch.fft.irfft2(x, s=(a, b), dim=(1, 2), norm='ortho')
        x = x.reshape(B, N, C)
        return x


class FocusModule(nn.Module):
    """Focus Module for local feature extraction"""
    def __init__(self, dim):
        super().__init__()
        self.conv0 = nn.Conv2d(dim, dim, 5, padding=2, groups=dim)
        self.conv_spatial = nn.Conv2d(dim, dim, 7, stride=1, padding=9, groups=dim, dilation=3)
        self.conv1 = nn.Conv2d(dim, dim, 1)

    def forward(self, x):
        u = x.clone()
        attn = self.conv0(x)
        attn = self.conv_spatial(attn)
        attn = self.conv1(attn)
        return u * attn


class HFConv(nn.Module):
    """High-order Focus Convolution"""
    def __init__(self, dim, order=4, feat_size=None):
        super().__init__()
        self.order = order
        # Use equal splits to allow staged summation in forward()
        self.dims = [dim // order] * order
        self.dims.reverse()
        self.total_dim = sum(self.dims)
        self.proj_in = nn.Conv2d(dim, 2 * self.total_dim, 1)

        self.dwconv = nn.ModuleList([
            nn.Conv2d(self.dims[i], self.dims[i], 3, padding=1, groups=self.dims[i])
            for i in range(order)
        ])

        self.proj_out = nn.Conv2d(self.total_dim, dim, 1)
        self.fms = nn.ModuleList([FocusModule(self.dims[i]) for i in range(order)])
        
        # Calculate FFT size based on feat_size
        if feat_size is None:
            # Default to 32x32 if not provided (safe fallback for hfblock4)
            h, w = 32, 32 // 2 + 1
        else:
            h, w = feat_size[0], feat_size[1] // 2 + 1
            
        self.glfilters = nn.ModuleList([GlobalLocalFilter(self.dims[i], h=h, w=w) for i in range(order)])

    def forward(self, x, spatial_size=None):
        B, C, H, W = x.shape
        fused_x = self.proj_in(x)
        x1, x2 = torch.chunk(fused_x, 2, dim=1)

        # Split into different orders
        x_splits = torch.split(x1, self.dims, dim=1)
        
        y = []
        for i in range(self.order):
            if i == 0:
                x_split = self.dwconv[i](x_splits[i])
            else:
                x_split = self.dwconv[i](x_splits[i] + y[i - 1])
            
            # Focus module
            x_split = self.fms[i](x_split)
            
            # Global-Local Filter
            _, _, h, w = x_split.shape
            x_split = x_split.flatten(2).transpose(1, 2)
            # spatial_size passed here is for reconstruction, but weight must match FFT size
            x_split = self.glfilters[i](x_split, spatial_size=(h, w))
            x_split = x_split.transpose(1, 2).reshape(B, self.dims[i], h, w)
            
            y.append(x_split)

        y = torch.cat(y, dim=1)
        # Handle x2 dimension mismatch if necessary (now handled by proj_in logic)
        y = y + x2
        y = self.proj_out(y)
        return y


class HFBlock(nn.Module):
    """High-order Focus Interaction Block"""
    def __init__(self, dim, order=4, feat_size=None):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.hfconv = HFConv(dim, order, feat_size=feat_size)
        self.norm2 = nn.LayerNorm(dim)
        self.mlp = nn.Sequential(
            nn.Linear(dim, 4 * dim),
            nn.GELU(),
            nn.Linear(4 * dim, dim)
        )

    def forward(self, x):
        B, C, H, W = x.shape
        # First sub-block
        shortcut = x
        x = x.flatten(2).transpose(1, 2)  # B, HW, C
        x = self.norm1(x)
        x = x.transpose(1, 2).reshape(B, C, H, W)
        x = self.hfconv(x)
        x = shortcut + x

        # Second sub-block
        shortcut = x
        x = x.flatten(2).transpose(1, 2)
        x = self.norm2(x)
        x = self.mlp(x)
        x = x.transpose(1, 2).reshape(B, C, H, W)
        x = shortcut + x
        
        return x


class MDAG(nn.Module):
    """Multi-Dilated Attention Gate"""
    def __init__(self, F_g, F_l, F_int):
        super().__init__()
        self.W_g = nn.Sequential(
            nn.Conv2d(F_g, F_int, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(F_int)
        )
        self.W_x = nn.Sequential(
            nn.Conv2d(F_l, F_int, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(F_int)
        )
        self.psi = nn.Sequential(
            nn.Conv2d(F_int, 1, kernel_size=1, stride=1, padding=0, bias=True),
            nn.BatchNorm2d(1),
            nn.Sigmoid()
        )
        self.relu = nn.ReLU(inplace=True)

    def forward(self, g, x):
        g1 = self.W_g(g)
        x1 = self.W_x(x)
        psi = self.relu(g1 + x1)
        psi = self.psi(psi)
        return x * psi


class LesionLocalizationModule(nn.Module):
    """Lesion Localization Module with hybrid Sobel filter"""
    def __init__(self, in_channels):
        super().__init__()
        self.conv = nn.Conv2d(in_channels, in_channels, 3, padding=1)
        
        # Sobel filters
        self.register_buffer('sobel_x', torch.tensor([
            [-1, 0, 1],
            [-2, 0, 2],
            [-1, 0, 1]
        ], dtype=torch.float32).view(1, 1, 3, 3))
        
        self.register_buffer('sobel_y', torch.tensor([
            [-1, -2, -1],
            [0, 0, 0],
            [1, 2, 1]
        ], dtype=torch.float32).view(1, 1, 3, 3))

    def forward(self, x):
        # Edge detection
        edges_x = F.conv2d(x, self.sobel_x.repeat(x.size(1), 1, 1, 1), 
                          padding=1, groups=x.size(1))
        edges_y = F.conv2d(x, self.sobel_y.repeat(x.size(1), 1, 1, 1), 
                          padding=1, groups=x.size(1))
        edges = torch.sqrt(edges_x ** 2 + edges_y ** 2 + 1e-6)
        
        # Combine with original features
        x = self.conv(x)
        return x + edges


class HFUNet(nn.Module):
    """HF-UNet: High-order Focus U-Net for Oral Ulcer Segmentation"""
    def __init__(self, in_channels=3, out_channels=1, base_dim=32):
        super().__init__()
        
        # Encoder
        self.enc1 = nn.Sequential(
            nn.Conv2d(in_channels, base_dim, 3, padding=1),
            nn.BatchNorm2d(base_dim),
            nn.ReLU(inplace=True)
        )
        self.pool1 = nn.MaxPool2d(2)
        
        self.enc2 = nn.Sequential(
            nn.Conv2d(base_dim, base_dim * 2, 3, padding=1),
            nn.BatchNorm2d(base_dim * 2),
            nn.ReLU(inplace=True)
        )
        self.pool2 = nn.MaxPool2d(2)
        
        self.enc3 = nn.Sequential(
            nn.Conv2d(base_dim * 2, base_dim * 4, 3, padding=1),
            nn.BatchNorm2d(base_dim * 4),
            nn.ReLU(inplace=True)
        )
        self.pool3 = nn.MaxPool2d(2)
        
        # Stages with HFBlock and LL-M
        # For 256x256 input:
        # pool1 -> 128
        # pool2 -> 64
        # pool3 -> 32
        self.hfblock4 = HFBlock(base_dim * 4, feat_size=(32, 32)) 
        self.llm4 = LesionLocalizationModule(base_dim * 4)
        self.enc4 = nn.Sequential(
            nn.Conv2d(base_dim * 4, base_dim * 8, 3, padding=1),
            nn.BatchNorm2d(base_dim * 8),
            nn.ReLU(inplace=True)
        )
        self.pool4 = nn.MaxPool2d(2)
        
        # Bottleneck
        # pool4 -> 16
        self.hfblock5 = HFBlock(base_dim * 8, feat_size=(16, 16))
        self.llm5 = LesionLocalizationModule(base_dim * 8)
        self.bottleneck = nn.Sequential(
            nn.Conv2d(base_dim * 8, base_dim * 16, 3, padding=1),
            nn.BatchNorm2d(base_dim * 16),
            nn.ReLU(inplace=True)
        )
        
        # Decoder with MDAG
        self.upconv4 = nn.ConvTranspose2d(base_dim * 16, base_dim * 8, 2, stride=2)
        self.mdag4 = MDAG(base_dim * 8, base_dim * 8, base_dim * 4)
        self.dec4 = nn.Sequential(
            nn.Conv2d(base_dim * 16, base_dim * 8, 3, padding=1),
            nn.BatchNorm2d(base_dim * 8),
            nn.ReLU(inplace=True)
        )
        
        self.upconv3 = nn.ConvTranspose2d(base_dim * 8, base_dim * 4, 2, stride=2)
        self.mdag3 = MDAG(base_dim * 4, base_dim * 4, base_dim * 2)
        self.dec3 = nn.Sequential(
            nn.Conv2d(base_dim * 8, base_dim * 4, 3, padding=1),
            nn.BatchNorm2d(base_dim * 4),
            nn.ReLU(inplace=True)
        )
        
        self.upconv2 = nn.ConvTranspose2d(base_dim * 4, base_dim * 2, 2, stride=2)
        self.mdag2 = MDAG(base_dim * 2, base_dim * 2, base_dim)
        self.dec2 = nn.Sequential(
            nn.Conv2d(base_dim * 4, base_dim * 2, 3, padding=1),
            nn.BatchNorm2d(base_dim * 2),
            nn.ReLU(inplace=True)
        )
        
        self.upconv1 = nn.ConvTranspose2d(base_dim * 2, base_dim, 2, stride=2)
        self.mdag1 = MDAG(base_dim, base_dim, base_dim // 2)
        self.dec1 = nn.Sequential(
            nn.Conv2d(base_dim * 2, base_dim, 3, padding=1),
            nn.BatchNorm2d(base_dim),
            nn.ReLU(inplace=True)
        )
        
        # Output
        self.out = nn.Conv2d(base_dim, out_channels, 1)
        
    def forward(self, x):
        # Encoder
        enc1 = self.enc1(x)
        enc2 = self.enc2(self.pool1(enc1))
        enc3 = self.enc3(self.pool2(enc2))
        
        # Stage 4 with HFBlock and LL-M
        x4 = self.hfblock4(self.pool3(enc3))
        x4 = self.llm4(x4)
        enc4 = self.enc4(x4)
        
        # Bottleneck
        x5 = self.hfblock5(self.pool4(enc4))
        x5 = self.llm5(x5)
        bottleneck = self.bottleneck(x5)
        
        # Decoder
        dec4 = self.upconv4(bottleneck)
        enc4_att = self.mdag4(dec4, enc4)
        dec4 = torch.cat([dec4, enc4_att], dim=1)
        dec4 = self.dec4(dec4)
        
        dec3 = self.upconv3(dec4)
        enc3_att = self.mdag3(dec3, enc3)
        dec3 = torch.cat([dec3, enc3_att], dim=1)
        dec3 = self.dec3(dec3)
        
        dec2 = self.upconv2(dec3)
        enc2_att = self.mdag2(dec2, enc2)
        dec2 = torch.cat([dec2, enc2_att], dim=1)
        dec2 = self.dec2(dec2)
        
        dec1 = self.upconv1(dec2)
        enc1_att = self.mdag1(dec1, enc1)
        dec1 = torch.cat([dec1, enc1_att], dim=1)
        dec1 = self.dec1(dec1)
        
        out = self.out(dec1)
        return torch.sigmoid(out)


def load_model(model_path, device='cpu'):
    """Load pre-trained HF-UNet model"""
    model = HFUNet(in_channels=3, out_channels=1, base_dim=32)
    
    try:
        checkpoint = torch.load(model_path, map_location=device)
        
        # Handle different checkpoint formats
        if isinstance(checkpoint, dict):
            if 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'])
            elif 'state_dict' in checkpoint:
                model.load_state_dict(checkpoint['state_dict'])
            else:
                model.load_state_dict(checkpoint)
        else:
            model.load_state_dict(checkpoint)
            
        model.to(device)
        model.eval()
        print(f"Model loaded successfully from {model_path}")
        return model
    except Exception as e:
        print(f"Error loading model: {e}")
        print("Initializing model with random weights...")
        model.to(device)
        model.eval()
        return model


if __name__ == "__main__":
    # Test model
    model = HFUNet()
    x = torch.randn(1, 3, 256, 256)
    y = model(x)
    print(f"Input shape: {x.shape}")
    print(f"Output shape: {y.shape}")
    print(f"Model parameters: {sum(p.numel() for p in model.parameters()):,}")
