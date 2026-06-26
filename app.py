from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    send_file
)

from config import Config

from models import db, Student, Subject, Mark, Attendance

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

from openpyxl import Workbook

from werkzeug.utils import secure_filename

from sqlalchemy import func, text

from datetime import date

import io
import os


app = Flask(__name__)
app.config.from_object(Config)
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db.init_app(app)
def get_grade_point(marks):

    if marks >= 90:
        return 10

    elif marks >= 80:
        return 9

    elif marks >= 70:
        return 8

    elif marks >= 60:
        return 7

    elif marks >= 50:
        return 6

    else:
        return 0

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            return redirect(url_for("dashboard"))

        return "Invalid Username or Password"

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    total_students = Student.query.count()
    total_subjects = Subject.query.count()
    total_results = Mark.query.count()

    marks = Mark.query.all()

    labels = []
    values = []

    total_marks = 0
    highest_marks = 0
    pass_students = 0
    fail_students = 0

    for mark in marks:

        labels.append(mark.subject.subject_name)
        values.append(mark.marks)

        total_marks += mark.marks

        if mark.marks > highest_marks:
            highest_marks = mark.marks

        if mark.marks >= 50:
            pass_students += 1
        else:
            fail_students += 1

    if len(marks) > 0:
        average_marks = round(total_marks / len(marks), 2)
    else:
        average_marks = 0

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_subjects=total_subjects,
        total_results=total_results,
        highest_marks=highest_marks,
        average_marks=average_marks,
        pass_students=pass_students,
        fail_students=fail_students,
        labels=labels,
        values=values
    )

@app.route("/add_student", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        # Upload Photo
        photo = request.files["photo"]

        filename = ""

        if photo and photo.filename != "":
            filename = secure_filename(photo.filename)
            photo.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

        student = Student(
    roll_no=request.form["roll_no"],
    name=request.form["name"],
    email=request.form["email"],
    department=request.form["department"],
    semester=request.form["semester"],
    password=request.form["password"],
    photo=filename
)

        db.session.add(student)
        db.session.commit()

        return redirect("/students")

    return render_template("add_student.html")


@app.route("/students")
def students():

    search = request.args.get("search")

    if search:

        students = Student.query.filter(
            Student.name.contains(search)
        ).all()

    else:

        students = Student.query.all()

    return render_template(
        "students.html",
        students=students
    )

@app.route("/edit_student/<int:id>", methods=["GET","POST"])
def edit_student(id):

    student = Student.query.get_or_404(id)

    if request.method == "POST":

        student.roll_no = request.form["roll_no"]
        student.name = request.form["name"]
        student.email = request.form["email"]
        student.department = request.form["department"]
        student.semester = request.form["semester"]

        db.session.commit()

        return redirect("/students")

    return render_template(
        "edit_student.html",
        student=student
    )

@app.route("/delete_student/<int:id>")
def delete_student(id):

    student = Student.query.get_or_404(id)

    db.session.delete(student)

    db.session.commit()

    return redirect("/students")

@app.route("/add_subject", methods=["GET","POST"])
def add_subject():

    if request.method == "POST":

        subject = Subject(

            subject_code=request.form["subject_code"],
            subject_name=request.form["subject_name"],
            credits=request.form["credits"]

        )

        db.session.add(subject)
        db.session.commit()

        return redirect("/subjects")

    return render_template("add_subject.html")

@app.route("/subjects")
def subjects():

    search = request.args.get("search")

    if search:

        subjects = Subject.query.filter(
            Subject.subject_name.contains(search)
        ).all()

    else:

        subjects = Subject.query.all()

    return render_template(
        "subjects.html",
        subjects=subjects,
        search=search
    )

@app.route("/marks", methods=["GET", "POST"])
def marks():

    if request.method == "POST":
        marks = int(request.form["marks"])

        mark = Mark(

            student_id=request.form["student_id"],
            subject_id=request.form["subject_id"],
            marks=marks

        )

        db.session.add(mark)
        db.session.commit()

        return redirect("/marks")

    students = Student.query.all()
    subjects = Subject.query.all()

    return render_template(
        "marks.html",
        students=students,
        subjects=subjects
    )

@app.route("/results")
def results():

    marks = Mark.query.all()

    return render_template(
        "result.html",
        marks=marks
    )

@app.route("/edit_mark/<int:id>", methods=["GET","POST"])
def edit_mark(id):

    mark = Mark.query.get_or_404(id)

    if request.method == "POST":

        mark.marks = request.form["marks"]

        db.session.commit()

        return redirect("/results")

    return render_template(
        "edit_mark.html",
        mark=mark
    )


@app.route("/delete_mark/<int:id>")
def delete_mark(id):

    mark = Mark.query.get_or_404(id)

    db.session.delete(mark)

    db.session.commit()

    return redirect("/results")


@app.route("/export_students")
def export_students():

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Students"

    sheet.append([
        "Roll No",
        "Name",
        "Email",
        "Department",
        "Semester"
    ])

    students = Student.query.all()

    for student in students:
        sheet.append([
            student.roll_no,
            student.name,
            student.email,
            student.department,
            student.semester
        ])

    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="students.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/edit_subject/<int:id>", methods=["GET", "POST"])
def edit_subject(id):

    subject = Subject.query.get_or_404(id)

    if request.method == "POST":

        subject.subject_code = request.form["subject_code"]
        subject.subject_name = request.form["subject_name"]
        subject.credits = request.form["credits"]

        db.session.commit()

        return redirect("/subjects")

    return render_template(
        "add_subject.html",
        subject=subject
    )

@app.route("/export_subjects")
def export_subjects():

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Subjects"

    sheet.append([
        "Subject Code",
        "Subject Name",
        "Credits"
    ])

    subjects = Subject.query.all()

    for subject in subjects:

        sheet.append([
            subject.subject_code,
            subject.subject_name,
            subject.credits
        ])

    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="subjects.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/cgpa/<int:student_id>")
def cgpa(student_id):

    student = Student.query.get_or_404(student_id)

    marks = Mark.query.filter_by(student_id=student_id).all()

    total_points = 0
    total_credits = 0

    for mark in marks:

        gp = get_grade_point(mark.marks)

        credits = mark.subject.credits

        total_points += gp * credits
        total_credits += credits

    if total_credits == 0:
        cgpa = 0
    else:
        cgpa = round(total_points / total_credits, 2)

    percentage = round((cgpa - 0.75) * 10, 2)

    return render_template(
        "cgpa.html",
        student=student,
        cgpa=cgpa,
        percentage=percentage,
        marks=marks
    )


@app.route("/delete_subject/<int:id>")
def delete_subject(id):

    subject = Subject.query.get_or_404(id)

    db.session.delete(subject)
    db.session.commit()

    return redirect("/subjects")

@app.route("/rank")
def rank():

    rankings = db.session.execute(text("""
    SELECT
        student.roll_no,
        student.name,
        SUM(mark.marks) AS total_marks,
        ROUND(AVG(mark.marks),2) AS percentage
    FROM student
    JOIN mark
    ON student.id = mark.student_id
    GROUP BY student.id
    ORDER BY total_marks DESC
    """)).fetchall()

    return render_template(
        "rank.html",
        rankings=rankings
    )

from reportlab.lib.pagesizes import letter

@app.route("/download_result/<int:student_id>")
def download_result(student_id):

    student = Student.query.get_or_404(student_id)

    marks = Mark.query.filter_by(student_id=student.id).all()

    total = sum(m.marks for m in marks)
    percentage = round(total / len(marks), 2) if marks else 0

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=letter)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(180, 770, "Student Report Card")

    pdf.setFont("Helvetica", 12)

    pdf.drawString(50,730,f"Roll No : {student.roll_no}")
    pdf.drawString(50,710,f"Name : {student.name}")
    pdf.drawString(50,690,f"Department : {student.department}")
    pdf.drawString(50,670,f"Semester : {student.semester}")

    y = 630

    pdf.drawString(50,y,"Subjects")
    pdf.drawString(300,y,"Marks")

    y -= 20

    for mark in marks:

        subject = Subject.query.get(mark.subject_id)

        pdf.drawString(50,y,subject.subject_name)
        pdf.drawString(300,y,str(mark.marks))

        y -= 20

    pdf.drawString(50,y-20,f"Total Marks : {total}")
    pdf.drawString(50,y-40,f"Percentage : {percentage}%")

    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{student.name}_Report.pdf",
        mimetype="application/pdf"
    )

@app.route("/export_results")
def export_results():

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Results"

    sheet.append([
        "Roll No",
        "Student Name",
        "Subject",
        "Marks",
        "Grade",
        "Status"
    ])

    marks = Mark.query.all()

    for mark in marks:

        if mark.marks >= 90:
            grade = "A+"
        elif mark.marks >= 80:
            grade = "A"
        elif mark.marks >= 70:
            grade = "B"
        elif mark.marks >= 60:
            grade = "C"
        elif mark.marks >= 50:
            grade = "D"
        else:
            grade = "F"

        status = "PASS" if mark.marks >= 50 else "FAIL"

        sheet.append([
            mark.student.roll_no,
            mark.student.name,
            mark.subject.subject_name,
            mark.marks,
            grade,
            status
        ])

    output = io.BytesIO()

    workbook.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Student_Results.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/profile/<int:id>")
def profile(id):

    student = Student.query.get_or_404(id)

    marks = Mark.query.filter_by(student_id=id).all()

    return render_template(
        "profile.html",
        student=student,
        marks=marks
    )

@app.route("/student_login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":

        roll_no = request.form["roll_no"]
        password = request.form["password"]

        student = Student.query.filter_by(
            roll_no=roll_no,
            password=password
        ).first()

        if student:

            session["student_id"] = student.id

            return redirect(url_for("student_dashboard"))

        return "Invalid Roll Number or Password"

    return render_template("student_login.html")

@app.route("/student_dashboard")
def student_dashboard():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    # Logged-in student
    student = Student.query.get(session["student_id"])

    # Student marks
    marks = Mark.query.filter_by(student_id=student.id).all()

    # Total Marks
    total_marks = sum(mark.marks for mark in marks)

    # Total Subjects
    total_subjects = len(marks)

    # Percentage
    if total_subjects > 0:
        percentage = round(total_marks / total_subjects, 2)
    else:
        percentage = 0

    # CGPA
    cgpa = round(percentage / 9.5, 2)

    # Pass / Fail
    pass_students = len([m for m in marks if m.marks >= 50])
    fail_students = len([m for m in marks if m.marks < 50])

    # Highest Marks
    highest_marks = max([m.marks for m in marks], default=0)

    # Chart Data
    labels = [mark.subject.subject_name for mark in marks]
    values = [mark.marks for mark in marks]

    # -------------------------
    # Student Rank
    # -------------------------

    students = Student.query.all()

    ranking = []

    for s in students:

        student_marks = Mark.query.filter_by(student_id=s.id).all()

        total = sum(m.marks for m in student_marks)

        ranking.append({
            "id": s.id,
            "total": total
        })

    ranking = sorted(
        ranking,
        key=lambda x: x["total"],
        reverse=True
    )

    rank = 0

    for i, r in enumerate(ranking):

        if r["id"] == student.id:
            rank = i + 1
            break

    total_students = len(students)

    return render_template(
        "student_dashboard.html",
        student=student,
        marks=marks,
        total_marks=total_marks,
        total_subjects=total_subjects,
        percentage=percentage,
        cgpa=cgpa,
        pass_students=pass_students,
        fail_students=fail_students,
        highest_marks=highest_marks,
        labels=labels,
        values=values,
        rank=rank,
        total_students=total_students
    )


@app.route("/student_logout")
def student_logout():
    session.pop("student_id", None)
    return redirect("/")

@app.route("/student_profile")
def student_profile():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    student = Student.query.get_or_404(session["student_id"])

    marks = Mark.query.filter_by(student_id=student.id).all()

    total_marks = sum(mark.marks for mark in marks)

    total_subjects = len(marks)

    if total_subjects > 0:
        percentage = round(total_marks / total_subjects, 2)
    else:
        percentage = 0

    cgpa = round(percentage / 9.5, 2)

    return render_template(
        "profile.html",
        student=student,
        marks=marks,
        total_marks=total_marks,
        percentage=percentage,
        cgpa=cgpa
    )


@app.route("/change_password", methods=["GET", "POST"])
def change_password():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    student = Student.query.get(session["student_id"])

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if student.password != current_password:
            return render_template(
                "change_password.html",
                error="Current password is incorrect."
            )

        if new_password != confirm_password:
            return render_template(
                "change_password.html",
                error="New passwords do not match."
            )

        student.password = new_password

        db.session.commit()

        return render_template(
            "change_password.html",
            success="Password updated successfully."
        )

    return render_template("change_password.html")

@app.route("/edit_student_profile", methods=["GET", "POST"])
def edit_student_profile():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    student = Student.query.get(session["student_id"])

    if request.method == "POST":

        student.name = request.form["name"]
        student.email = request.form["email"]

        # Update photo
        photo = request.files.get("photo")

        if photo and photo.filename != "":
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            student.photo = filename

        db.session.commit()

        flash("Profile Updated Successfully!", "success")

        return redirect(url_for("student_profile"))

    return render_template(
        "edit_student_profile.html",
        student=student
    )

@app.route("/attendance")
def attendance():

    search = request.args.get("search")

    if search:

        attendance = Attendance.query.join(Student).filter(
            Student.name.contains(search)
        ).all()

    else:

        attendance = Attendance.query.all()

    total_records = len(attendance)

    present_count = len([a for a in attendance if a.status == "Present"])
    absent_count = len([a for a in attendance if a.status == "Absent"])

    return render_template(
        "attendance.html",
        attendance=attendance,
        search=search,
        total_records=total_records,
        present_count=present_count,
        absent_count=absent_count
    )
@app.route("/delete_attendance/<int:id>")
def delete_attendance(id):

    attendance = Attendance.query.get_or_404(id)

    db.session.delete(attendance)
    db.session.commit()

    flash("Attendance deleted successfully!")

    return redirect(url_for("attendance"))


@app.route("/edit_attendance/<int:id>", methods=["GET", "POST"])
def edit_attendance(id):

    attendance = Attendance.query.get_or_404(id)

    students = Student.query.all()
    subjects = Subject.query.all()

    if request.method == "POST":

        attendance.student_id = request.form["student_id"]
        attendance.subject_id = request.form["subject_id"]
        attendance.date = request.form["date"]
        attendance.status = request.form["status"]

        db.session.commit()

        return redirect(url_for("attendance"))

    return render_template(
        "edit_attendance.html",
        attendance=attendance,
        students=students,
        subjects=subjects
    )

@app.route("/add_attendance", methods=["GET", "POST"])
def add_attendance():

    if request.method == "POST":

        attendance = Attendance(
            student_id=request.form["student_id"],
            subject_id=request.form["subject_id"],
            date=request.form["date"],
            status=request.form["status"]
        )

        db.session.add(attendance)
        db.session.commit()

        return redirect(url_for("attendance"))

    students = Student.query.all()
    subjects = Subject.query.all()

    return render_template(
        "add_attendance.html",
        students=students,
        subjects=subjects
    )

@app.route("/export_attendance")
def export_attendance():

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Attendance"

    sheet.append([
        "Student",
        "Subject",
        "Date",
        "Status"
    ])

    attendance = Attendance.query.all()

    for a in attendance:

        sheet.append([
            a.student.name,
            a.subject.subject_name,
            str(a.date),
            a.status
        ])

    output = io.BytesIO()

    workbook.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Attendance.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/attendance_pdf")
def attendance_pdf():

    attendance = Attendance.query.all()

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=letter)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(170, 770, "Attendance Report")

    pdf.setFont("Helvetica-Bold", 12)

    y = 730

    pdf.drawString(40, y, "Student")
    pdf.drawString(180, y, "Subject")
    pdf.drawString(340, y, "Date")
    pdf.drawString(460, y, "Status")

    y -= 20

    pdf.setFont("Helvetica", 11)

    for a in attendance:

        pdf.drawString(40, y, a.student.name)
        pdf.drawString(180, y, a.subject.subject_name)
        pdf.drawString(340, y, str(a.date))
        pdf.drawString(460, y, a.status)

        y -= 20

        if y < 50:
            pdf.showPage()
            pdf.setFont("Helvetica", 11)
            y = 770

    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Attendance_Report.pdf",
        mimetype="application/pdf"
    )

@app.route("/student_attendance")
def student_attendance():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    student = Student.query.get(session["student_id"])

    attendance = Attendance.query.filter_by(
        student_id=student.id
    ).all()

    total_classes = len(attendance)

    present = len([a for a in attendance if a.status == "Present"])
    absent = len([a for a in attendance if a.status == "Absent"])

    if total_classes > 0:
        percentage = round((present / total_classes) * 100, 2)
    else:
        percentage = 0

    return render_template(
        "student_attendance.html",
        student=student,
        attendance=attendance,
        total_classes=total_classes,
        present=present,
        absent=absent,
        percentage=percentage
    )

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)