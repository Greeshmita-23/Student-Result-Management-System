from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Student(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(20))
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    department = db.Column(db.String(50))
    semester = db.Column(db.String(20))
    password = db.Column(db.String(100))
    photo = db.Column(db.String(200))
    
class Subject(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    subject_code = db.Column(db.String(20), unique=True, nullable=False)

    subject_name = db.Column(db.String(100), nullable=False)

    credits = db.Column(db.Integer)

    def __repr__(self):
        return self.subject_name
    
class Mark(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("student.id"),
        nullable=False
    )

    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subject.id"),
        nullable=False
    )

    marks = db.Column(db.Integer)

    student = db.relationship("Student")
    subject = db.relationship("Subject")

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))

    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))

    date = db.Column(db.Date, nullable=False)

    status = db.Column(db.String(20), nullable=False)

    student = db.relationship("Student", backref="attendance")

    subject = db.relationship("Subject", backref="attendance")