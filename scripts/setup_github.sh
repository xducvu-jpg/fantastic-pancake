#!/usr/bin/env bash
# Tạo nhãn, milestone, issue khởi đầu. Chạy lại không tạo trùng.
set -euo pipefail
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1
command -v gh >/dev/null || { echo "Cần cài GitHub CLI (gh)"; exit 1; }

if [ "$DRY" = 1 ]; then REPO="(repo hiện tại)"; MS=""; IS=""
else
  REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
  MS=$(gh api "repos/$REPO/milestones?state=all&per_page=100" -q '.[].title')
  IS=$(gh issue list --state all --limit 500 --json title -q '.[].title')
fi
run() { if [ "$DRY" = 1 ]; then echo "DRY: $*"; else "$@" >/dev/null; fi; }

for l in "data:0e8a16" "analysis:1d76db" "report:5319e7" "ethics:b60205" "repro:fbca04"; do
  run gh label create "${l%%:*}" --color "${l##*:}" --force
done

M1="M1 - Ý tưởng (tuần 4)"; M2="M2 - Đề xuất và SAP (tuần 8)"
M3="M3 - Giữa tiến độ (tuần 12)"; M4="M4 - Báo cáo cuối (tuần 15)"
for m in "$M1" "$M2" "$M3" "$M4"; do
  grep -qxF -- "$m" <<<"$MS" || run gh api "repos/$REPO/milestones" -f "title=$m"
done

issue() { # tiêu đề, milestone, nhãn, tệp
  grep -qxF -- "$1" <<<"$IS" || run gh issue create --title "$1" --milestone "$2" --label "$3" --body "Hoàn thành \`$4\`."
}
issue "01 Câu hỏi lâm sàng: bản ý tưởng" "$M1" report docs/01_CLINICAL_QUESTION_TEMPLATE.md
issue "02 Kiểm toán dữ liệu" "$M2" data docs/02_DATA_AUDIT_TEMPLATE.md
issue "03 Tổng quan y văn" "$M2" report docs/03_LITERATURE_REVIEW_TEMPLATE.md
issue "04 Kế hoạch tái lập" "$M2" repro docs/04_REPRODUCIBILITY_PLAN_TEMPLATE.md
issue "05 Kế hoạch phân tích thống kê" "$M2" analysis docs/05_STATISTICAL_ANALYSIS_PLAN.md
issue "07A Sàng lọc đạo đức" "$M2" ethics docs/07_ETHICAL_REVIEW_TEMPLATE.md
issue "06 Đánh giá kết quả: bản nháp" "$M3" analysis docs/06_MODEL_EVALUATION_TEMPLATE.md
issue "Phát hành v0.5.0" "$M3" repro releases/README.md
issue "07B Đánh giá đạo đức đầy đủ" "$M4" ethics docs/07_ETHICAL_REVIEW_TEMPLATE.md
issue "08 Tổng kết" "$M4" report docs/08_PROJECT_REFLECTION_TEMPLATE.md
issue "Báo cáo cuối và phát hành v1.0.0" "$M4" report reports/final_report.md
echo "Xong. Bảng Kanban tạo tay: Projects > New project > Board (To Do / In Progress / Review / Done)."
