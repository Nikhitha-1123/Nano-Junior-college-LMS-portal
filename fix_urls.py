import os

# Fix dashboard.html
with open('templates/faculty/dashboard.html', 'r') as f:
    content = f.read()
content = content.replace('faculty_take_attendance', 'faculty_attendance')
with open('templates/faculty/dashboard.html', 'w') as f:
    f.write(content)

# Fix take_attendance.html
with open('templates/faculty/take_attendance.html', 'r') as f:
    content = f.read()
content = content.replace('faculty_take_attendance', 'faculty_attendance')
with open('templates/faculty/take_attendance.html', 'w') as f:
    f.write(content)

# Fix attendance.html
with open('templates/faculty/attendance.html', 'r') as f:
    content = f.read()
content = content.replace('faculty_take_attendance', 'faculty_attendance')
with open('templates/faculty/attendance.html', 'w') as f:
    f.write(content)

print('Done!')
