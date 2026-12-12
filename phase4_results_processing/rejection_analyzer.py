
import json
from collections import Counter

try:
    from phase4_results_processing.database_manager import (
        get_rejection_details,
        save_rejection_reasons,
        get_report_directory
    )

except ModuleNotFoundError:
    from database_manager import (
        get_rejection_details,
        save_rejection_reasons,
        get_report_directory
    )
from openpyxl import Workbook


def export_rejection_report(reason_counts):

    output_dir = get_report_directory()

    file_path = output_dir / "resume_analysis.xlsx"

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Resume Analysis"

    sheet["A1"] = "گزارش تحلیل دلایل عدم تطبیق رزومه"
    sheet.append(["مهارت یا دلیل", "سطح موردنیاز", "تعداد تکرار"])

    for reason, count in reason_counts.most_common():

        if isinstance(reason, tuple):
            skill_name, required_level = reason
            sheet.append([skill_name, required_level, count])

        else:
            sheet.append([reason, "-", count])

    sheet.column_dimensions["A"].width = 40
    sheet.column_dimensions["B"].width = 20
    sheet.column_dimensions["C"].width = 18

    sheet.sheet_view.rightToLeft = True

    workbook.save(file_path)

    return file_path


def analyze_rejection_reasons(results=None):

    if results is None:
        rows = get_rejection_details()
    else:
        rows = [
            (result.get("rejection_details"),)
            for result in results
            if result.get("final_result") in ("no_match", "partial_match")
        ]

    reason_counts = Counter()

    for row in rows:

        if not row[0]:
            continue

        reasons = json.loads(row[0]) if isinstance(row[0], str) else row[0]

        # هر دلیل یا مهارت در هر آگهی فقط یک بار شمرده شود
        unique_reasons = set()

        for reason in reasons:

            if isinstance(reason, str) and reason.strip():

                unique_reasons.add(reason.strip())

            elif isinstance(reason, dict):

                skill_name = reason.get("name")
                required_level = reason.get("required_level")

                if skill_name and required_level:
                    unique_reasons.add(
                        (skill_name.strip(), required_level.strip())
                    )

        reason_counts.update(unique_reasons)

    # ذخیره نتایج در دیتابیس
    save_rejection_reasons(reason_counts)

    report_path = export_rejection_report(reason_counts)

    return reason_counts, report_path


if __name__ == "__main__":
    analyze_rejection_reasons()
