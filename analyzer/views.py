from django.db.models import Sum
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from io import BytesIO
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .code_analyzer import analyze_python_code
from .models import AnalysisHistory
import ast


def get_severity(issue):
    issue_lower = issue.lower()

    high_keywords = [
        "use of eval()",
        "use of exec()",
    ]

    medium_keywords = [
        "bare except",
        "nested loop",
        "code complexity",
        "too long",
        "too many parameters",
        "assigned but never used",
        "unused import",
        "magic number",
        "duplicate",
        "is empty",
        "nested function",
        "mutable default",
        "private function",
        "too many return",
        "equality comparison",
        "parameter",
    ]

    for keyword in high_keywords:
        if keyword in issue_lower:
            return "High"

    for keyword in medium_keywords:
        if keyword in issue_lower:
            return "Medium"

    return "Low"


def home(request):
    result = ""
    issues = []
    issue_details = []
    syntax_error = False

    high_count = 0
    medium_count = 0
    low_count = 0

    if request.method == "POST":
        language = request.POST.get("language")
        code = request.POST.get("code")

        if language == "python":
            try:
                ast.parse(code)
                result = analyze_python_code(code)
                

                if result != "No issues found!":
                        issues = [
                        line.strip()
                        for line in result.splitlines()
                        if line.strip()
                    ]

                for issue in issues:
                        severity = get_severity(issue)

                        issue_details.append({
                            "message": issue,
                            "severity": severity
                        })

                        if severity == "High":
                            high_count += 1
                        elif severity == "Medium":
                            medium_count += 1
                        else:
                            low_count += 1

                AnalysisHistory.objects.create(
                    language=language,
                    source_code=code,
                    status="Issues Found" if issues else "Completed",
                    total_issues=len(issues),
                    high_count=high_count,
                    medium_count=medium_count,
                    low_count=low_count

                )

            except SyntaxError as e:
                syntax_error = True
                result = f"Syntax Error: {e}"

                AnalysisHistory.objects.create(
                language=language,
                status="Syntax Error",
                source_code=code,
                total_issues=0,
                high_count=0,
                medium_count=0,
                low_count=0
                )
        else:
            result = "Analysis is currently available only for Python."

    total_analyses = AnalysisHistory.objects.count()

    summary = AnalysisHistory.objects.aggregate(
    total_issues=Sum("total_issues"),
    high=Sum("high_count"),
    medium=Sum("medium_count"),
    low=Sum("low_count")
    )

    return render(
        request,
        "analyzer/home.html",
        {
        "result": result,
        "issues": issues,
        "issue_details": issue_details,
        "high_count": high_count,
        "medium_count": medium_count,
        "low_count": low_count,
        "total_analyses": total_analyses,
        "total_issues": summary["total_issues"] or 0,
        "total_high": summary["high"] or 0,
        "total_medium": summary["medium"] or 0,
        "total_low": summary["low"] or 0,
        "syntax_error": syntax_error,
    }
)
# def home(request):
#     return render(request, "analyzer/home.html")
def analysis_history(request):
    records = AnalysisHistory.objects.all().order_by('-created_at')

    return render(
        request,
        "analyzer/history.html",
        {"records": records}
    )



def analysis_detail(request, record_id):
    record = get_object_or_404(AnalysisHistory, id=record_id)

    issues = []
    issue_details = []
    syntax_error_message = ""

    if record.status == "Syntax Error":
        try:
            ast.parse(record.source_code)
        except SyntaxError as e:
            syntax_error_message = f"Syntax Error: {e}"

    else:
        result = analyze_python_code(record.source_code)

        if result != "No issues found!":
            issues = [
                line.strip()
                for line in result.splitlines()
                if line.strip()
            ]

        for issue in issues:
            issue_details.append({
                "message": issue,
                "severity": get_severity(issue)
            })

    return render(
        request,
        "analyzer/analysis_detail.html",
        {
            "record": record,
            "issues": issues,
            "issue_details": issue_details,
            "syntax_error_message": syntax_error_message
        }
    )

@require_POST
def delete_analysis(request, record_id):
    record = get_object_or_404(AnalysisHistory, id=record_id)

    record.delete()

    return redirect('analysis_history')



def export_analysis_pdf(request, record_id):
    record = get_object_or_404(AnalysisHistory, id=record_id)

    issues = []
    syntax_error_message = ""

    if record.status == "Syntax Error":
        try:
            ast.parse(record.source_code)
        except SyntaxError as e:
            syntax_error_message = f"Syntax Error: {e}"

    else:
        result = analyze_python_code(record.source_code)

        if result != "No issues found!":
            issues = [
                line.strip()
                for line in result.splitlines()
                if line.strip()
            ]

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.setTitle(f"PyInspect Analysis Report #{record.id}")

    # Report heading
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 800, "PyInspect Analysis Report")

    # Analysis information
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 770, f"Analysis ID: {record.id}")
    pdf.drawString(50, 750, f"Language: {record.language}")
    pdf.drawString(50, 730, f"Status: {record.status}")
    pdf.drawString(
        50, 710,
        f"Date: {record.created_at.strftime('%d-%m-%Y %I:%M %p')}"
    )

    pdf.drawString(50, 680, f"Total Issues: {record.total_issues}")
    pdf.drawString(50, 660, f"High: {record.high_count}")
    pdf.drawString(50, 640, f"Medium: {record.medium_count}")
    pdf.drawString(50, 620, f"Low: {record.low_count}")

    # Submitted source code
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, 580, "Submitted Source Code")

    pdf.setFont("Courier", 8)
    y = 560

    for line in record.source_code.splitlines():
        if y < 60:
            pdf.showPage()
            pdf.setFont("Courier", 8)
            y = 800

        pdf.drawString(50, y, line[:100])
        y -= 12

    # Analysis findings
    pdf.showPage()
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, 800, "Analysis Findings")

    pdf.setFont("Helvetica", 10)
    y = 770

    if syntax_error_message:
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(50, y, "SYNTAX ERROR")
        y -= 25

        pdf.setFont("Helvetica", 10)
        for line in syntax_error_message.splitlines():
            pdf.drawString(50, y, line[:100])
            y -= 18

    elif issues:
        for issue in issues:
            severity = get_severity(issue)

            if y < 60:
                pdf.showPage()
                pdf.setFont("Helvetica", 10)
                y = 800

            pdf.drawString(50, y, f"[{severity}] {issue[:100]}")
            y -= 20

    else:
        pdf.drawString(50, y, "No issues found!")

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="pyinspect_report_{record.id}.pdf"'
    )

    return response
