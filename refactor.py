import os
import re

html_files = [
    "auth.html", "bloodbank.html", "chatbot.html", "dashboard.html",
    "donor.html", "emergency.html", "hospital.html", "index.html"
]

for file_name in html_files:
    file_path = os.path.join(".", file_name)
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    content = re.sub(
        r'<script>\s*tailwind\.config.*?=\s*\{.*?\}\s*</script>',
        '<script src="tailwind-config.js"></script>',
        content,
        flags=re.DOTALL
    )
    
    content = re.sub(
        r'<style>.*?</style>',
        '<link rel="stylesheet" href="global.css" />',
        content,
        flags=re.DOTALL
    )
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
        
print("Refactored all HTML files!")
