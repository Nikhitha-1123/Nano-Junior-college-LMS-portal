# LMS (Learning Management System) - Test Plan Document

## Project Overview
This LMS is a Django-based web application designed for Intermediate College (MPC/BIPC streams). It manages students, faculty, parents, and administrative operations with role-based access control.

---

## 1. Admin/Principal Setup (Initial Configuration)

### 1.1 System Configuration Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| ADMIN-001 | Stream Creation | Create MPC and BIPC streams | Streams appear in database |
| ADMIN-002 | Grade/Year Creation | Create grades (11th, 12th) | Grades listed in admin |
| ADMIN-003 | Section Creation | Create sections (A, B) for each grade | Sections associated with grades |
| ADMIN-004 | Subject Assignment | Assign subjects to streams (Math, Physics for MPC; Biology for BIPC) | Subjects linked to streams |
| ADMIN-005 | Academic Year | Set current academic year (2024-2025) | Year active for class sections |

### 1.2 User Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| ADMIN-006 | Create Student | Add individual student with roll number, grade, section, stream | Student profile created |
| ADMIN-007 | Bulk Student Upload | Upload Excel with student data | Multiple students created |
| ADMIN-008 | Create Faculty | Add faculty with employee ID, department, qualifications | Faculty profile created |
| ADMIN-009 | Create Parent | Link parent to student(s) | Parent can view children |
| ADMIN-010 | Assign Subjects to Faculty | Assign subjects to specific faculty | Faculty sees only assigned subjects |
| ADMIN-011 | Class-Faculty Mapping | Assign faculty to class sections | Faculty sees assigned classes |

---

## 2. Authentication & Authorization Tests

### 2.1 Login Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| AUTH-001 | Student Login | Login with roll number and password | Redirected to student dashboard |
| AUTH-002 | Faculty Login | Login with username and password | Redirected to faculty dashboard |
| AUTH-003 | Parent Login | Login with username and password | Redirected to parent dashboard |
| AUTH-004 | Principal Login | Login with username and password | Redirected to principal dashboard |
| AUTH-005 | Invalid Credentials | Login with wrong password | Error message displayed |
| AUTH-006 | Role-Based Redirect | Each role redirects to correct dashboard | Correct URL for each role |

### 2.2 Access Control Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| AUTH-007 | Student Access Faculty Page | Student tries to access faculty URL | 403 Forbidden |
| AUTH-008 | Faculty Access Principal Page | Faculty tries to access principal URL | 403 Forbidden |
| AUTH-009 | Unauthenticated Access | Access dashboard without login | Redirected to login |

---

## 3. Student Workflow Tests

### 3.1 Dashboard Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| STUD-001 | Dashboard Display | Login as student and view dashboard | Shows branch, year, section, subjects |
| STUD-002 | Upcoming Events | View upcoming exams/holidays | Events displayed |
| STUD-003 | Today's Schedule | View today's timetable | Schedule for current day |
| STUD-004 | Attendance Summary | View attendance percentage | Current month attendance % shown |
| STUD-005 | Pending Assessments | View upcoming quizzes/exams | Pending assessments listed |

### 3.2 Learning Features Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| STUD-006 | View Subjects | View list of subjects | Subjects for student's class shown |
| STUD-007 | Download Notes | Access study materials | Files downloadable |
| STUD-008 | View Timetable | Access class schedule | Weekly schedule displayed |
| STUD-009 | View Materials by Subject | Filter materials by subject | Filtered results shown |

### 3.3 Assessment Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| STUD-010 | View Available Exams | List of available assessments | Shows pending assessments |
| STUD-011 | Attempt Quiz | Start and submit quiz | Status changes to submitted |
| STUD-012 | Quiz Timer | Quiz with time limit | Auto-submit when time expires |
| STUD-013 | View Past Results | View previous exam results | Results with marks displayed |
| STUD-014 | View Feedback | View graded assignment feedback | Feedback text shown |

### 3.4 Performance Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| STUD-015 | Internal Marks | View marks by subject | Marks table displayed |
| STUD-016 | Attendance Percentage | View attendance details | Percentage calculated correctly |
| STUD-017 | Progress Overview | View overall performance | Summary statistics shown |

---

## 4. Faculty Workflow Tests

### 4.1 Dashboard Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| FAC-001 | Assigned Classes | View assigned class sections | Only assigned classes shown |
| FAC-002 | Assigned Subjects | View assigned subjects | Only assigned subjects visible |
| FAC-003 | Faculty Dashboard Stats | View teaching schedule, upcoming assessments | Dashboard data displayed |

### 4.2 Student Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| FAC-004 | View Students | List students in assigned classes | Student list displayed |
| FAC-005 | Student Details | View individual student info | Results, attendance shown |
| FAC-006 | Search Student | Search by roll number/name | Search results shown |

### 4.3 Attendance Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| FAC-007 | Take Attendance | Mark present/absent for class | Records saved to database |
| FAC-008 | Edit Attendance | Modify attendance after marking | Changes saved |
| FAC-009 | View Class Attendance | View attendance history | Attendance list displayed |
| FAC-010 | Attendance Date Selection | Select specific date | Attendance for date shown |

### 4.4 Assessment & Results Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| FAC-011 | Create Quiz | Create new quiz with questions | Quiz created successfully |
| FAC-012 | Create Assignment | Create assignment | Assignment created |
| FAC-013 | Set Quiz Timer | Set duration for quiz | Timer works during exam |
| FAC-014 | Enter Marks | Input marks for students | Marks saved to database |
| FAC-015 | Calculate Percentage | Auto-calculate percentage | Calculated correctly |
| FAC-016 | View Submitted Assessments | View student submissions | Submissions listed |

### 4.5 Content Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| FAC-017 | Upload PDF | Upload PDF study material | File uploaded successfully |
| FAC-018 | Upload Video | Upload video content | Video accessible |
| FAC-019 | Add External Link | Add YouTube/external link | Link clickable |
| FAC-020 | Delete Material | Remove study material | Material removed |

---

## 5. Parent Workflow Tests

### 5.1 Dashboard Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PAR-001 | View Children | See linked children | Children listed |
| PAR-002 | Child Dashboard | View child's overview | Child's attendance, results shown |
| PAR-003 | View Events | See upcoming events | Events displayed |

### 5.2 Child Monitoring Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PAR-004 | Child Results | View child's marks | Results displayed |
| PAR-005 | Child Attendance | View child's attendance | Attendance history shown |
| PAR-006 | Monthly Summary | View monthly attendance | Summary percentages correct |

### 5.3 Access Control Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PAR-007 | Access Other Child | Try to access another parent's child | 403 Forbidden |

---

## 6. Principal/Admin Workflow Tests

### 6.1 Dashboard Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PRIN-001 | Overview Statistics | View total students, faculty | Numbers displayed |
| PRIN-002 | Recent Activity | View recent results, events | Activity listed |
| PRIN-003 | Fee Collection | View fees collected | Amount displayed |

### 6.2 Student Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PRIN-004 | View All Students | List all students | Full list with details |
| PRIN-005 | Search Student | Search by student ID | Student found |
| PRIN-006 | Student Detail | View complete student profile | All data shown |
| PRIN-007 | Add Student | Create new student | Student created |
| PRIN-008 | Edit Student | Modify student information | Changes saved |
| PRIN-009 | Delete Student | Remove student | Student deactivated |

### 6.3 Faculty Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PRIN-010 | View All Faculty | List all faculty members | Faculty list displayed |
| PRIN-011 | Faculty Detail | View faculty profile | Details shown |
| PRIN-012 | Faculty Classes | View classes taught by faculty | Classes listed |
| PRIN-013 | Add Faculty | Create new faculty | Faculty created |
| PRIN-014 | Assign Subjects | Assign subjects to faculty | Assignment saved |

### 6.4 Reports & Analytics Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PRIN-015 | Branch Performance | View branch-wise results | Performance data shown |
| PRIN-016 | Subject Toppers | View top performing students | Toppers listed |
| PRIN-017 | Low Attendance | Identify low attendance students | List generated |
| PRIN-018 | Attendance Overview | View overall attendance | Summary statistics |

### 6.5 Fee Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PRIN-019 | Fee Structure | Set fee for each grade | Structure saved |
| PRIN-020 | View Payments | View all fee payments | Payment history |
| PRIN-021 | Fee Collection Report | View total collected | Amount calculated |
| PRIN-022 | Pending Fees | View pending payments | List shown |

### 6.6 Event Management Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PRIN-023 | Create Event | Create exam/holiday | Event created |
| PRIN-024 | Assign Event to Grade | Link event to specific grade | Event visible to grade |

---

## 7. Backend/Calculation Tests

### 7.1 Attendance Calculation Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| CALC-001 | Attendance % | Calculate (present/total)*100 | Correct percentage |
| CALC-002 | Monthly Summary | Aggregate monthly attendance | Summary accurate |
| CALC-003 | Multiple Statuses | Handle present, absent, late, excused | All counted correctly |

### 7.2 Marks Calculation Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| CALC-004 | Percentage | (marks_obtained/total_marks)*100 | Correct |
| CALC-005 | Grade Assignment | Auto-assign grade based on percentage | A/B/C/D/F correct |
| CALC-006 | Weighted Average | Calculate weighted internal score | Correct average |

### 7.3 Data Integrity Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| CALC-007 | Unique Attendance | One record per student per day | No duplicates |
| CALC-008 | Unique Results | One result per student per assessment | No duplicates |

---

## 8. Integration Tests

### 8.1 Cross-Module Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| INT-001 | Student-Attendance Link | Attendance reflects in student view | Data consistent |
| INT-002 | Faculty-Assessment Link | Assessments show faculty name | Correct attribution |
| INT-003 | Parent-Child Link | Parent sees only linked children | Access controlled |
| INT-004 | Stream-Subject Link | Subjects filtered by stream | MPC gets Math, BIPC gets Bio |

### 8.2 Workflow Integration Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| INT-005 | Full Student Flow | Login → Dashboard → Exam → Results | Complete flow works |
| INT-006 | Full Faculty Flow | Login → Take Attendance → Upload Marks | Complete flow works |
| INT-007 | Full Admin Flow | Login → Add Student → Generate Report | Complete flow works |

---

## 9. UI/UX Tests

### 9.1 Responsive Design Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| UI-001 | Desktop View | View on 1920x1080 | Proper layout |
| UI-002 | Tablet View | View on 768px width | Responsive layout |
| UI-003 | Mobile View | View on 375px width | Mobile-friendly |

### 9.2 Navigation Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| UI-004 | Sidebar Navigation | Click menu items | Correct page loads |
| UI-005 | Breadcrumbs | Navigate via breadcrumbs | Path shown correctly |
| UI-006 | Logout | Click logout | Redirected to login |

---

## 10. Performance & Security Tests

### 10.1 Performance Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| PERF-001 | Page Load Time | Dashboard load | < 3 seconds |
| PERF-002 | Large Data | Load 1000+ students | Paginated correctly |
| PERF-003 | File Upload | Upload large PDF (10MB) | Upload completes |

### 10.2 Security Tests
| Test Case ID | Feature | Description | Expected Result |
|--------------|---------|-------------|-----------------|
| SEC-001 | SQL Injection | Test input fields | No injection possible |
| SEC-002 | XSS Prevention | Test script input | Script escaped |
| SEC-003 | Password Storage | Verify hashed passwords | Not stored plain text |
| SEC-004 | Session Timeout | Inactive user | Session expires |

---

## Test Data Requirements

### Users Needed
- 1 Principal user
- 5 Faculty users  
- 20 Student users (10 MPC, 10 BIPC)
- 10 Parent users

### Academic Data Needed
- 2 Streams (MPC, BIPC)
- 2 Grades (11th, 12th)
- 4 Sections (11A, 11B, 12A, 12B)
- 10 Subjects (5 per stream)
- 1 Academic Year (2024-2025)

### Sample Data
- 50 Attendance records
- 20 Assessment submissions
- 100 Result records
- 20 Study materials
- 10 Events

---

## Test Environment Setup

### Prerequisites
```
bash
# Run migrations
python manage.py migrate

# Create test users
python manage.py create_test_users

# Load sample data
python manage.py setup_data
```

### Test Credentials
| Role | Username | Password |
|------|----------|----------|
| Principal | principal | testpass123 |
| Faculty | faculty1 | testpass123 |
| Student | student1 | testpass123 |
| Parent | parent1 | testpass123 |

---

## Risk Areas Identified

1. **Role-based access control** - Critical for data security
2. **Attendance calculation** - Complex formulas for percentage
3. **Quiz timer functionality** - JavaScript timing issues
4. **File upload handling** - Size limits, format validation
5. **Parent-child relationship** - Access control bugs
6. **Stream-based filtering** - MPC/BIPC subject separation
7. **Marks entry validation** - Passing marks, total marks logic

---

## Test Execution Priority

### High Priority (Must Test)
1. Authentication & Role-Based Access
2. Student Login & Dashboard
3. Faculty Take Attendance
4. Faculty Enter Marks
5. Principal View All Students

### Medium Priority
1. Quiz Attempt & Submission
2. Parent View Child Data
3. Study Material Upload/Download
4. Fee Management

### Low Priority
1. Chat Functionality
2. Event Creation
3. UI/UX Polish

---

## Sign-Off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Test Lead | | | |
| QA Engineer | | | |
| Project Manager | | | |
