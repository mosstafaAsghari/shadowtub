import re

with open("app/static/index.html", "r", encoding="utf-8") as f:
    html = f.read()

with open("app/static/style.css", "r", encoding="utf-8") as f:
    css = f.read()

with open("app/static/app.js", "r", encoding="utf-8") as f:
    js = f.read()

# Replace <link rel="stylesheet" href="/static/style.css"> with <style>...</style>
html = html.replace('<link rel="stylesheet" href="/static/style.css">', f'<style>\n{css}\n</style>')

# Replace <script src="/static/app.js"></script> with <script>...</script>
html = html.replace('<script src="/static/app.js"></script>', f'<script>\n{js}\n</script>')

# Remove /static/ paths from manifest/icons if running from file://
html = html.replace('href="/static/manifest.json"', 'href="manifest.json"')

with open("shadowtube_standalone.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Created standalone single-file: shadowtube_standalone.html")
