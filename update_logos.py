import os
import re

logo_url = 'https://www.tdi.fr/pub/menu/logo_header.png'

# 1. login.html
login_file = 'templates/login.html'
with open(login_file, 'r', encoding='utf-8') as f:
    content = f.read()

content = re.sub(
    r'<div class="logo-icon">E</div>\s*<h1>E-<span>Learning</span></h1>',
    f'<img src="{logo_url}" alt="TDI Logo" style="max-height: 80px; margin-bottom: var(--space-md);">',
    content
)
with open(login_file, 'w', encoding='utf-8') as f:
    f.write(content)

# 2. learner files
learner_dir = 'templates/learner'
for filename in os.listdir(learner_dir):
    if filename.endswith('.html'):
        filepath = os.path.join(learner_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        content = re.sub(
            r'<div class="logo">E</div>\s*<div class="brand-text">E-<span>Learning</span></div>',
            f'<img src="{logo_url}" alt="TDI Logo" style="max-height: 40px; margin-right: 15px;">',
            content
        )
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

# 3. admin files
admin_dir = 'templates/admin'
for filename in os.listdir(admin_dir):
    if filename.endswith('.html'):
        filepath = os.path.join(admin_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        content = re.sub(
            r'<div class="logo">E</div>\s*<div class="sidebar-brand-text">.*?</div>',
            f'<img src="{logo_url}" alt="TDI Logo" style="max-height: 40px;">',
            content,
            flags=re.DOTALL
        )
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

print("Replaced across all templates!")
