with open(r'models\hf_unet.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Replace line 1084 (index 1083)
lines[1083] = '        print("Successfully loaded checkpoint weights!")\n'

with open(r'models\hf_unet.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("Fixed line 1084 - removed emoji")
