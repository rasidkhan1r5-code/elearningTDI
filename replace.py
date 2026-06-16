import os
import re

html_files = []
for root, _, files in os.walk('templates'):
    for f in files:
        if f.endswith('.html'):
            html_files.append(os.path.join(root, f))

for filepath in html_files:
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # replace <div class="logo">E</div>
    content = re.sub(
        r'<div class="logo">[^<]*</div>',
        r'<div class="logo" style="background: transparent; padding: 0;"><img src="https://www.tdi.fr/pub/menu/logo_header.png" alt="Logo" style="height: 40px; object-fit: contain;"></div>',
        content
    )
    # replace <div class="logo-icon">E</div>
    content = re.sub(
        r'<div class="logo-icon">[^<]*</div>',
        r'<div class="logo-icon" style="background: transparent; padding: 0;"><img src="https://www.tdi.fr/pub/menu/logo_header.png" alt="Logo" style="height: 80px; object-fit: contain;"></div>',
        content
    )
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

print("Updated all templates with the logo.")
