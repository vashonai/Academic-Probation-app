from flask import Flask, flash, redirect, render_template, request, url_for, flash
import psycopg2
import os
from dotenv import load_dotenv
import janus_swi as janus
from email.message import EmailMessage
import smtplib

# Load environment variables from .env
load_dotenv()

# Create database connection
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()

# Prolog
janus.consult("resources/kb.pl")

# Create database tables
with open('./resources/models.sql', 'r') as f:
    sql = f.read()
    cur.execute(sql)
    conn.commit()

# Web server
app = Flask(__name__)
app.secret_key="HulmyYtkA0{%'h>"

# Main page
@app.route("/")
def index():
    return render_template("main.html")

@app.route("/studentSignup", methods=['GET', 'POST'])
def studentSignup():
    if request.method == 'POST':
        # Create student record
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO Student
            (name, email, school, programme)
            VALUES
            (%(name)s, %(email)s, %(school)s, %(programme)s)
            RETURNING id
            """,
            request.form
        )
        conn.commit()

        # Show newly created record id to user at the login page
        flash(f"Successfully created records! Here's your ID: {cur.fetchone()[0]}", "success")
        return redirect(url_for("studentLogin"))

    return render_template(
        "auth/studentSignup.html",
        schools=[schoolEntry['X'] for schoolEntry in list(janus.query("school(X)."))],
        programmes=[programme['X'] for programme in list(janus.query("programme(X)."))]
    )

@app.route("/studentLogin", methods=['GET', 'POST'])
def studentLogin():
    if request.method == 'POST':
        # Validate that id exists and is non-empty
        if len(request.form['id']) == 0:
            flash("Student id not provided", "danger")
            return render_template("auth/studentLogin.html")

        cur = conn.cursor()

        # Validate that id exists
        cur.execute("SELECT id FROM Student WHERE id = %(id)s", request.form)

        if cur.fetchone() is None:
            flash("A student record with this id does not exist", "danger")
            return render_template("auth/studentLogin.html")

        return redirect(url_for("studentReport", studentId=request.form['id']))

    return render_template("auth/studentLogin.html")

@app.route("/adminLogin", methods=['GET', 'POST'])
def adminLogin():
    temp_path = "auth/adminLogin.html"

    if request.method == 'POST':
        # Validate that name exists and is non-empty
        if len(request.form['name']) == 0:
            return render_template(temp_path, error='Admin name not provided')

        # Validate credentials
        result = janus.query_once('admin(X).', { 'X': request.form['name'] })
        if not result['truth']:
            return render_template(temp_path, error='Invalid login')

        return redirect(url_for("adminDashboard"))

    return render_template('auth/adminLogin.html')

@app.route("/admin")
def adminDashboard():
    # Load dashboard with default gpa
    default_gpa = janus.query_once('default_gpa(X).')['X']
    return render_template('admin/dashboard.html', default_gpa=default_gpa)

@app.route("/admin/add-module", methods=['GET', 'POST'])
def addModule():
    if request.method == 'POST':
        try:
            cur = conn.cursor()

            # Add module
            cur.execute(
                """
                INSERT INTO Module
                VALUES
                (%(module)s, %(credits)s)
                """,
                request.form
            )
            flash(f"Successfully added \"{request.form['module']}\"", "success")
        except psycopg2.errors.UniqueViolation:
            flash(f"A module with this name already exists", "danger")
        finally:
            # End transaction and commit to the database
            conn.commit()

    return render_template('admin/add-module.html')

@app.route("/admin/record-grade", methods=['GET', 'POST'])
def recordGrade():
    cur = conn.cursor()

    if request.method == 'POST':
        # Get credit amount for the module
        cur.execute("SELECT credits FROM Module WHERE module = (%(module)s)", request.form)
        credits = cur.fetchone()[0]

        grade = request.form['gp']
        gradePoints = None

        if grade == '':
            # If no grade was supplied, calculate grade points earned that meets a default gpa stored in prolog
            gradePoints = janus.query_once('getDefaultPoints(Credits, Result).', { 'Credits': credits })['Result']
        else:
            # Calculate grade points earned (grade * credits)
            grade = int(grade)
            gradePoints = janus.query_once('getGradePoints(Grade, Credits, Result).', {
                'Grade': grade,
                'Credits': credits
            })['Result']

        # Merge grade points into form data dict
        formData = dict(request.form)
        formData.update({ 'gp': gradePoints })

        # Insert into db
        try:
            cur.execute(
                """
                INSERT INTO ModuleDetails
                VALUES
                (%(module)s, %(year)s, %(semester)s, %(studentId)s, %(gp)s)
                """,
                formData
            )
        except psycopg2.errors.UniqueViolation:
            flash("A grade was recorded for this student's module attempt in the semester", "error")
            return redirect(url_for('adminDashboard'))
        finally:
            conn.commit()

        flash("Successfully recorded grade!")
        return redirect(url_for('adminDashboard'))

    # Fetch all modules for the dropdown menu
    cur.execute(
        """
        SELECT module FROM Module
        """
    )

    return render_template(
        'admin/record-grade.html',
        modules=[res[0] for res in cur.fetchall()],
        studentId=request.args['id'] if 'id' in request.args else None,
    )

@app.route("/admin/find-student", methods=['GET'])
def findStudent():
    results = None
    cur = conn.cursor()

    if 'query' in request.args:
        # A query was supplied
        # Fetch at most 20 student records with a name matching the query
        query = f"%{request.args['query']}%"
        cur.execute("SELECT id, name FROM Student WHERE name ILIKE %s LIMIT 20", (query,))
    else:
        # A query wasn't supplied
        # Fetch the first 20 student records ordered by name
        query = ""
        cur.execute("SELECT id, name FROM Student ORDER BY name ASC LIMIT 20")

    results = cur.fetchall()
    return render_template("admin/find-student.html", query=query.replace("%", ""), results=results)

@app.route("/student-report/<int:studentId>", methods=['GET'])
def studentReport(studentId):
    if 'year' in request.args:
        report = generateStudentReport(studentId, request.args['year'])

        if report['isGenerated']:
            return render_template(
                "student-report.html",
                isGenerated=True,
                year=request.args['year'],
                studentId=studentId,
                studentName=report['studentName'],
                values=report['values'],
                cumulativeGPA=report['cumulativeGPA'],
                defaultGPA=report['defaultGPA']
            )
        else:
            return render_template("student-report.html", isGenerated=False, year=request.args['year'])

    return render_template("student-report.html", isGenerated=False, year="")

def generateStudentReport(studentId, year):
    values = []

    cur = conn.cursor()

    # Fetch student name from id
    cur.execute("SELECT name FROM Student WHERE id = %s", (studentId,))
    studentName = cur.fetchone()[0]

    # Generate GPA for each semester (if available)
    for i in range(2):
        cur.execute(
            """
            SELECT
                md.gradepoints,
                m.credits
            FROM ModuleDetails md
            INNER JOIN Module m on m.module = md.module
            WHERE studentId = %s AND year = %s AND semester = %s
            """,
            (studentId, year, i + 1)
        )

        res = cur.fetchall()
        if len(res) == 0:
            continue

        # tuples aren't converted to lists with janus
        # db adapter returns gradepoint as a Decimal class so it needs to be converted to a float
        # before querying
        for i in range(len(res)):
            res[i] = list(res[i])
            res[i][0] = float(res[i][0])

        # Get total grade points and credits
        result = janus.query_once('getTotals(L, TGP, TCR).', { 'L': res })

        values.append({
            'GP': result['TGP'],
            'CR': result['TCR'],
            'GPA': janus.query_once('getGPA(TGP, TCR, GPA).', result)['GPA']
        })

    if len(values) == 0:
        return {
            'isGenerated': False,
            'studentId': studentId,
            'studentName': studentName,
            'defaultGPA': janus.query_once('default_gpa(X).')['X']
        }

    # Add all total grade points and credits
    totals = janus.query_once('getTotals(L, TGP, TCR).', { 'L': [[entry['GP'], entry['CR']] for entry in values] })

    # Calculate gpa from those totals
    cumulativeGPA = janus.query_once('getGPA(TGP, TCR, GPA)', totals)['GPA']

    return {
        'isGenerated': True,
        'studentId': studentId,
        'studentName': studentName,
        'values': values,
        'cumulativeGPA': cumulativeGPA,
        'defaultGPA': janus.query_once('default_gpa(X).')['X']
    }

@app.route("/change-default-gpa", methods=['POST'])
def changeDefaultGPA():
    # Remove all related facts and assert a new fact
    janus.query_once("retractall(default_gpa(_)).")
    janus.query_once("assert(default_gpa(X)).", { 'X': request.form['default-gpa'] })
    return redirect(url_for('adminDashboard'))



##########################################################
GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
############################################################

#function to get the record from database
def fetch_student_module_data():
    cur = conn.cursor()
    cur.execute("""
        SELECT md.studentId, s.name, s.email, s.programme, s.school, md.gradePoints, m.credits
        FROM ModuleDetails md
        JOIN Module m ON md.module = m.module
        JOIN Student s ON md.studentId = s.id
    """)
    rows = cur.fetchall()
    return rows

# Calculate GPA using Prolog and return students below the GPA threshold
def calculate_gpa_with_prolog(records):
    student_records = {}

    # Group records by studentId
    for studentId, name, email, programme, school, gradePoints, credits in records:
        if studentId not in student_records:
            student_records[studentId] = {
                "name": name,
                "email": email,
                "programme": programme,
                "school": school,
                "modules": []
            }
        student_records[studentId]["modules"].append([float(gradePoints), int(credits)])

    results = []

    # Connect to Prolog and calculate GPA for each student
    for studentId, data in student_records.items():
        # Fetching default gpa which is the minimum gpa needed to avoid probation
        defaultGPA = janus.query_once('default_gpa(X).')['X']

        # Calculate GPA
        modules = data["modules"]
        studentGPA = janus.query_once("getTotals(Records, TGP, TCR),getGPA(TGP, TCR, GPA).", { 'Records': modules })['GPA']

        if studentGPA < defaultGPA:
            programme_director_email = janus.query_once("programme_director(P, Email).", { 'P': data['programme'] })['Email']
            faculty_admin_email = janus.query_once("in_faculty(Faculty, School), faculty_admin(Faculty, Email).", { 'School': data['school'] })['Email']
            # Append student results including emails to alert
            results.append({
                "studentId": studentId,
                "name": data["name"],
                "programme": data["programme"],
                "school": data["school"],
                "email": data["email"],
                "gpa": studentGPA,
                "director_email": programme_director_email,  # Fallback message
                "faculty_admin_email": faculty_admin_email  # Fallback message
            })

    return results

# Function to send email alert to faculty admin and programme director
def send_email(to_email, subject, message):
    msg = EmailMessage()
    msg.set_content(message)
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = to_email

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.send_message(msg)

# Route to render the student list and alert form
@app.route("/admin/alert", methods=["GET"])
def alert_form():
    records = fetch_student_module_data()
    students = calculate_gpa_with_prolog(records)  # Fetch students below GPA 2.0
    return render_template("/admin/alert.html", students=students)

# Route to send an email warning to the student, faculty admin, and programme director
@app.route("/send_email", methods=["POST"])
def email_student():
    student_id = request.form.get("student_id")
    student_name = request.form.get("student_name")
    student_email = request.form.get("student_email")
    student_gpa = request.form.get("student_gpa")
    director_email = request.form.get("director_email")
    faculty_admin_email = request.form.get("faculty_admin_email")
    student_school = request.form.get("student_school")
    student_programme = request.form.get("student_programme")

    subject = "Academic Probation Warning"
    message = f"Dear {student_name},\n\nYou are currently entrolled in the programme {student_programme}, within {student_school}.\nYour current GPA is {student_gpa}, which is below the academic probation threshold.\nPlease consult your academic advisor for assistance.\n\nBest regards,\nUniversity Administration"

    # Validate email addresses
    if student_email and student_email.lower() != "none":
        send_email(student_email, subject, message)
        flash(f"Email sent to {student_name} ({student_email})", "success")
    else:
        flash(f"Could not send email to student: Invalid or missing address.", "error")

    if director_email and director_email.lower() != "none":
        director_subject = f"Academic Probation Alert for {student_name}"
        director_message = f"Dear Programme Director,\n\nThe following student is currently on academic probation:\n" \
                           f"Name: {student_name}\nGPA: {student_gpa}\n\nBest regards,\nUniversity Administration"
        send_email(director_email, director_subject, director_message)
        flash(f"Email sent to the Programme Director @ {director_email}", "success")
    else:
        flash(f"Could not send email to programme director: Invalid or missing address.", "error")

    if faculty_admin_email and faculty_admin_email.lower() != "none":
        faculty_subject = f"Academic Probation Alert for {student_name}"
        faculty_message = f"Dear Faculty Admin,\n\nThe following student is currently on academic probation:\n" \
                          f"Name: {student_name}\nGPA: {student_gpa}\n\nBest regards,\nUniversity Administration"
        send_email(faculty_admin_email, faculty_subject, faculty_message)
        flash(f"Email sent to the Faculty Administrator @ {faculty_admin_email}", "success")
    else:
        flash(f"Could not send email to faculty admin: Invalid or missing address.", "error")

    return redirect(url_for("alert_form"))

if __name__ == '__main__':
    app.run()