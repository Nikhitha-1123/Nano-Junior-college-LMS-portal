# Add messages block to take_attendance.html
with open('templates/faculty/take_attendance.html', 'r') as f:
    content = f.read()

# Find and replace to add messages block
old_text = """{% block content %}
<div class="container mt-4 slide-in">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h2 class="text-primary fw-bold mb-0">
            <i class="fas fa-clipboard-list me-2"></i> Take Daily Attendance
        </h2>"""

new_text = """{% block content %}
<!-- Messages -->
{% if messages %}
<div class="container mt-4">
    {% for message in messages %}
    <div class="alert alert-{{ message.tags }} alert-dismissible fade show" role="alert">
        {{ message }}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    </div>
    {% endfor %}
</div>
{% endif %}

<div class="container mt-4 slide-in">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h2 class="text-primary fw-bold mb-0">
            <i class="fas fa-clipboard-list me-2"></i> Take Daily Attendance
        </h2>"""

content = content.replace(old_text, new_text)

with open('templates/faculty/take_attendance.html', 'w') as f:
    f.write(content)

print('Done!')
