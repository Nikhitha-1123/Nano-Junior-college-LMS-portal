# Fix the broken __str__ method in academics/models.py

with open('academics/models.py', 'r') as f:
    content = f.read()

# Fix the broken __str__ method - find by line number and replace
lines = content.split('\n')

# Find and fix line 102 which has the broken __str__ method
new_lines = []
for i, line in enumerate(lines):
    if 'def __str__(self"{self.class_section):' in line:
        new_lines.append('    def __str__(self):')
    elif "return f} - {self.subject} - {self.get_day_display()}\"" in line:
        new_lines.append('        return f"{self.class_section} - {self.subject} - {self.get_day_display()}"')
    else:
        new_lines.append(line)

content = '\n'.join(new_lines)

with open('academics/models.py', 'w') as f:
    f.write(content)

print('Fixed!')
