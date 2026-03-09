# Simplify take_attendance.html - show only Roll No and Name in boxes with color coding

with open('templates/faculty/take_attendance.html', 'r') as f:
    content = f.read()

# Find and replace the table section
old_table = """                {% if students %}
                <div class="table-responsive">
                    <table class="table table-modern">
                        <thead class="bg-light">
                            <tr>
                                <th class="ps-4" style="width: 50px;">
                                    <div class="form-check">
                                        <input class="form-check-input" type="checkbox" id="selectAll" onchange="toggleAll(this)">
                                    </div>
                                </th>
                                <th>Roll No</th>
                                <th>Student Name</th>
                                <th>Branch</th>
                                <th>Year</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for student in students %}
                            <tr>
                                <td class="ps-4">
                                    {% with student_id=student.id|stringformat:"s" %}
                                    {% with attendance_record=attendance_records|get_item:student_id %}
                                    <div class="form-check">
                                        <input class="form-check-input student-checkbox" 
                                               type="checkbox" 
                                               id="student_{{ student.id }}" 
                                               name="attendance"
                                               value="{{ student.id }}"
                                               data-student-id="{{ student.id }}"
                                               {% if attendance_record.status == 'present' or not attendance_record %}checked{% endif %}>
                                    </div>
                                    {% endwith %}
                                    {% endwith %}
                                </td>
                                <td class="fw-bold text-dark">{{ student.student_id|default:forloop.counter }}</td>
                                <td class="text-secondary">{{ student.user.get_full_name|default:student.user.username }}</td>
                                <td class="text-secondary">{{ student.stream|default:"-" }}</td>
                                <td class="text-secondary">{{ student.year|default:"-" }}</td>
                                <td>
                                    {% with student_id=student.id|stringformat:"s" %}
                                    {% with attendance_record=attendance_records|get_item:student_id %}
                                    {% if attendance_record %}
                                        {% if attendance_record.status == 'present' %}
                                        <span class="badge badge-modern badge-success">
                                            <i class="fas fa-check-circle me-1"></i> Present
                                        </span>
                                        {% elif attendance_record.status == 'absent' %}
                                        <span class="badge badge-modern badge-danger">
                                            <i class="fas fa-times-circle me-1"></i> Absent
                                        </span>
                                        {% elif attendance_record.status == 'late' %}
                                        <span class="badge badge-modern badge-warning">
                                            <i class="fas fa-clock me-1"></i> Late
                                        </span>
                                        {% else %}
                                        <span class="badge badge-modern badge-secondary">
                                            {{ attendance_record.get_status_display }}
                                        </span>
                                        {% endif %}
                                    {% else %}
                                    <span class="badge badge-modern badge-success">
                                        <i class="fas fa-check-circle me-1"></i> Present
                                    </span>
                                    {% endif %}
                                    {% endwith %}
                                    {% endwith %}
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>"""

new_table = """                {% if students %}
                <div class="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-3">
                    {% for student in students %}
                    {% with student_id=student.id|stringformat:"s" %}
                    {% with attendance_record=attendance_records|get_item:student_id %}
                    <div class="col student-box" data-student-id="{{ student.id }}">
                        <div class="student-attendance-box h-100 p-3" id="box_{{ student.id }}">
                            <div class="d-flex align-items-center justify-content-between">
                                <div class="d-flex align-items-center">
                                    <div class="form-check me-3">
                                        <input class="form-check-input student-checkbox" 
                                               type="checkbox" 
                                               id="student_{{ student.id }}" 
                                               name="attendance"
                                               value="{{ student.id }}"
                                               data-student-id="{{ student.id }}"
                                               onchange="toggleBoxColor('{{ student.id }}')"
                                               {% if attendance_record.status == 'present' or not attendance_record %}checked{% endif %}>
                                    </div>
                                    <div>
                                        <div class="fw-bold text-dark">{{ student.student_id|default:forloop.counter }}</div>
                                        <div class="text-secondary small">{{ student.user.get_full_name|default:student.user.username }}</div>
                                    </div>
                                </div>
                                <div class="attendance-status" id="status_{{ student.id }}">
                                    {% if attendance_record.status == 'absent' %}
                                    <span class="badge bg-danger">Absent</span>
                                    {% else %}
                                    <span class="badge bg-success">Present</span>
                                    {% endif %}
                                </div>
                            </div>
                        </div>
                    </div>
                    {% endwith %}
                    {% endwith %}
                    {% endfor %}
                </div>"""

content = content.replace(old_table, new_table)

# Update JavaScript to handle box colors
old_js = """<script>
function toggleAll(source) {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        checkbox.checked = source.checked;
    });
}

function markAllPresent() {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        checkbox.checked = true;
    });
    document.getElementById('selectAll').checked = true;
}

function markAllAbsent() {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        checkbox.checked = false;
    });
    document.getElementById('selectAll').checked = false;
}

document.addEventListener('DOMContentLoaded', function() {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    const selectAll = document.getElementById('selectAll');
    
    if (selectAll && checkboxes.length > 0) {
        checkboxes.forEach(checkbox => {
            checkbox.addEventListener('change', function() {
                const allChecked = Array.from(checkboxes).every(cb => cb.checked);
                const someChecked = Array.from(checkboxes).some(cb => cb.checked);
                selectAll.checked = allChecked;
                selectAll.indeterminate = someChecked && !allChecked;
            });
        });
    }
});
</script>"""

new_js = """<script>
function toggleBoxColor(studentId) {
    const checkbox = document.getElementById('student_' + studentId);
    const box = document.getElementById('box_' + studentId);
    const status = document.getElementById('status_' + studentId);
    
    if (checkbox.checked) {
        box.classList.remove('bg-danger-subtle', 'border-danger');
        box.classList.add('bg-success-subtle', 'border-success');
        status.innerHTML = '<span class="badge bg-success">Present</span>';
    } else {
        box.classList.remove('bg-success-subtle', 'border-success');
        box.classList.add('bg-danger-subtle', 'border-danger');
        status.innerHTML = '<span class="badge bg-danger">Absent</span>';
    }
}

function toggleAll(source) {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        checkbox.checked = source.checked;
        const studentId = checkbox.getAttribute('data-student-id');
        toggleBoxColor(studentId);
    });
}

function markAllPresent() {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        checkbox.checked = true;
        const studentId = checkbox.getAttribute('data-student-id');
        toggleBoxColor(studentId);
    });
    document.getElementById('selectAll').checked = true;
}

function markAllAbsent() {
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        checkbox.checked = false;
        const studentId = checkbox.getAttribute('data-student-id');
        toggleBoxColor(studentId);
    });
    document.getElementById('selectAll').checked = false;
}

document.addEventListener('DOMContentLoaded', function() {
    // Initialize box colors based on current state
    const checkboxes = document.querySelectorAll('.student-checkbox');
    checkboxes.forEach(checkbox => {
        const studentId = checkbox.getAttribute('data-student-id');
        toggleBoxColor(studentId);
    });
});
</script>"""

content = content.replace(old_js, new_js)

# Update the selectAll checkbox (remove it since we're using boxes now)
old_select_all = """                                <th class="ps-4" style="width: 50px;">
                                    <div class="form-check">
                                        <input class="form-check-input" type="checkbox" id="selectAll" onchange="toggleAll(this)">
                                    </div>
                                </th>"""

new_select_all = """                                <th class="ps-4" style="width: 50px;">
                                    <div class="form-check">
                                        <input class="form-check-input" type="checkbox" id="selectAll" onchange="toggleAll(this)" checked>
                                    </div>
                                </th>"""

content = content.replace(old_select_all, new_select_all)

# Add CSS for the boxes
old_style = """{% block extra_css %}"""

new_style = """{% block extra_css %}
<style>
.student-attendance-box {
    border: 2px solid #dee2e6;
    border-radius: 10px;
    background-color: #f8f9fa;
    transition: all 0.3s ease;
    cursor: pointer;
}
.student-attendance-box:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
}
.student-attendance-box.bg-success-subtle {
    background-color: #d1e7dd !important;
    border-color: #198754 !important;
}
.student-attendance-box.bg-danger-subtle {
    background-color: #f8d7da !important;
    border-color: #dc3545 !important;
}
.student-box {
    cursor: pointer;
}
</style>"""

content = content.replace(old_style, new_style)

with open('templates/faculty/take_attendance.html', 'w') as f:
    f.write(content)

print('Done!')
