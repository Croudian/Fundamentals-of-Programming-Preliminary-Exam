from flask import Flask, render_template, request, session

app = Flask(__name__)
app.secret_key = "your_secret_key"

# ---------------------------
# Helper Functions
# ---------------------------
def calculate_attendance(absences):
    if absences >= 4:
        return 0, True
    return max(100 - (10 * absences), 0), False

def calculate_class_standing(quizzes, requirements, recitation):
    return (0.4 * quizzes) + (0.3 * requirements) + (0.3 * recitation)

def calculate_term_grade(exam, attendance, class_standing):
    return (0.6 * exam) + (0.1 * attendance) + (0.3 * class_standing)

def required_midterm_and_finals(prelim, target):
    """
    Given prelim grade and target overall,
    find minimum midterm & finals grade needed (assuming equal performance).
    Formula: Overall = 0.2*Prelim + 0.3*Midterm + 0.5*Final
    """
    remaining = target - (0.2 * prelim)
    needed_each = remaining / 0.8  # distribute across midterm (30%) and finals (50%)
    return round(needed_each, 2), round(needed_each, 2)


# ---------------------------
# Routes
# ---------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        form_type = request.form.get("form_type")

        try:
            absences = int(request.form.get("absences", 0))
            exam = float(request.form.get("exam", 0))
            quizzes = float(request.form.get("quizzes", 0))
            requirements = float(request.form.get("requirements", 0))
            recitation = float(request.form.get("recitation", 0))

            # Input validation
            if not (0 <= exam <= 100 and 0 <= quizzes <= 100 and 
                    0 <= requirements <= 100 and 0 <= recitation <= 100 and absences >= 0):
                result = {"error": "Invalid input! Please enter values in the correct range."}
            else:
                attendance, failed = calculate_attendance(absences)

                if failed:
                    result = {"failed": True}
                else:
                    class_standing = calculate_class_standing(quizzes, requirements, recitation)
                    term_grade = calculate_term_grade(exam, attendance, class_standing)

                    # ---------------- PRELIM ----------------
                    if form_type == "prelim":
                        session["prelim"] = round(term_grade, 2)

                        pass_mid, pass_final = required_midterm_and_finals(session["prelim"], 75)
                        dean_mid, dean_final = required_midterm_and_finals(session["prelim"], 90)

                        result = {
                            "type": "Prelim",
                            "grade": session["prelim"],
                            "requirements": {
                                "pass": (pass_mid, pass_final),
                                "dean": (dean_mid, dean_final)
                            }
                        }

                    # ---------------- MIDTERM ----------------
                    elif form_type == "midterm":
                        session["midterm"] = round(term_grade, 2)

                        prelim = session.get("prelim", 0)
                        midterm = session["midterm"]

                        # Solve for Final only
                        needed_final_pass = round((75 - (0.2 * prelim + 0.3 * midterm)) / 0.5, 2)
                        needed_final_dean = round((90 - (0.2 * prelim + 0.3 * midterm)) / 0.5, 2)

                        result = {
                            "type": "Midterm",
                            "grade": session["midterm"],
                            "requirements": {
                                "pass": (needed_final_pass,),
                                "dean": (needed_final_dean,)
                            }
                        }

                    # ---------------- FINALS ----------------
                    elif form_type == "finals":
                        session["final"] = round(term_grade, 2)

                        prelim = session.get("prelim", 0)
                        midterm = session.get("midterm", 0)
                        final = session["final"]

                        overall = round((0.2 * prelim) + (0.3 * midterm) + (0.5 * final), 2)

                        # Requirement checks
                        needed_mid_pass = (75 - (0.2 * prelim) - (0.5 * final)) / 0.3
                        needed_final_pass = (75 - (0.2 * prelim) - (0.3 * midterm)) / 0.5

                        needed_mid_dean = (90 - (0.2 * prelim) - (0.5 * final)) / 0.3
                        needed_final_dean = (90 - (0.2 * prelim) - (0.3 * midterm)) / 0.5

                        result = {
                            "type": "Finals",
                            "grade": session["final"],
                            "overall": overall,
                            "status": "PASSED" if overall >= 75 else "FAILED",
                            "requirements": {
                                "pass": (round(needed_mid_pass, 2), round(needed_final_pass, 2)),
                                "dean": (round(needed_mid_dean, 2), round(needed_final_dean, 2))
                            }
                        }

        except ValueError:
            result = {"error": "Please enter valid numbers."}

    return render_template("Mainpage.html", result=result)


if __name__ == "__main__":
    app.run(debug=True)
