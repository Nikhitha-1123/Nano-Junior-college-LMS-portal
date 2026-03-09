# Fix faculty/views.py
with open('faculty/views.py', 'r') as f:
    content = f.read()
content = content.replace('reverse("faculty_take_attendance")', 'reverse("faculty_attendance")')
with open('faculty/views.py', 'w') as f:
    f.write(content)
print('Done!')
