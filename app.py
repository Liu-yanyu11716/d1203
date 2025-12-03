from flask import Flask, render_template, request
import json

app = Flask(__name__)

# --- 核心邏輯：GPA 換算規則字典 ---
# 這裡定義分數區間 (min_score) 對應的 GPA 點數
SCALES = {
    "taiwan_43": {
        "name": "台灣常見 4.3 制 (NTU等)",
        "ranges": [
            (80, 100, 4.3), (70, 79, 4.0), (60, 69, 3.0), (50, 59, 2.0), (0, 49, 0.0)
            # 註：實際學校規則可能更細 (如 A-, B+)，此為簡化範例
            # 完整版應包含: 90-100:4.3, 85-89:4.0, 80-84:3.7 等
        ]
    },
    "us_40": {
        "name": "美國標準 4.0 制",
        "ranges": [
            (90, 100, 4.0), (80, 89, 3.0), (70, 79, 2.0), (60, 69, 1.0), (0, 59, 0.0)
        ]
    },
    "jasso": {
        "name": "日本 JASSO 制 (3.0滿分)",
        "ranges": [
            (80, 100, 3.0), (70, 79, 2.0), (60, 69, 1.0), (0, 59, 0.0)
        ]
    }
}

def get_point(score, scale_type):
    """根據選擇的制度將分數轉換為 GPA 點數"""
    rules = SCALES.get(scale_type, SCALES['us_40'])['ranges']
    # 對於台灣較細的規則，通常建議由高到低判斷
    # 這裡為了演示簡單，使用簡單區間邏輯，建議依據實際需求擴充 rules
    # 這裡演示一個通用的查找邏輯 (假設 rules 沒照順序排，我們排序它)
    sorted_rules = sorted(rules, key=lambda x: x[0], reverse=True)
    
    for min_s, max_s, point in sorted_rules:
        if min_s <= score <= max_s:
            return point
    return 0.0

def reverse_estimate(target_gpa, scale_type):
    """反向換算：GPA -> 預估平均分數"""
    # 这是一个估算值，使用线性插值或取区间中位数
    rules = SCALES.get(scale_type, SCALES['us_40'])['ranges']
    sorted_rules = sorted(rules, key=lambda x: x[2], reverse=True) # 依 GPA 排序
    
    # 簡單邏輯：找到最接近的 GPA 區間，回傳該區間的中位數
    for min_s, max_s, point in sorted_rules:
        if target_gpa >= point:
            # 稍微做一點插值會更準，這裡回傳區間平均作為估算
            return (min_s + max_s) / 2
    return 0

@app.route('/', methods=['GET', 'POST'])
def index():
    result = None
    subjects_data = []
    grade_distribution = {"A": 0, "B": 0, "C": 0, "D": 0, "F": 0}
    
    if request.method == 'POST':
        # 處理計算請求
        if 'calculate' in request.form:
            scale_type = request.form.get('scale_type')
            scores = request.form.getlist('score')
            credits = request.form.getlist('credit')
            names = request.form.getlist('subject_name')
            
            total_points = 0
            total_credits = 0
            
            for i in range(len(scores)):
                try:
                    s_score = float(scores[i])
                    s_credit = float(credits[i])
                    s_name = names[i]
                    
                    # 取得單科 GPA
                    s_gpa = get_point(s_score, scale_type)
                    
                    # 統計分佈 (簡單以分數區分作為視覺化範例)
                    if s_score >= 90: grade_distribution["A"] += 1
                    elif s_score >= 80: grade_distribution["B"] += 1
                    elif s_score >= 70: grade_distribution["C"] += 1
                    elif s_score >= 60: grade_distribution["D"] += 1
                    else: grade_distribution["F"] += 1

                    # 計算加權
                    total_points += s_gpa * s_credit
                    total_credits += s_credit
                    
                    subjects_data.append({
                        "name": s_name,
                        "score": s_score,
                        "credit": s_credit,
                        "gpa": s_gpa
                    })
                except ValueError:
                    continue
            
            final_gpa = round(total_points / total_credits, 2) if total_credits > 0 else 0.0
            
            result = {
                "final_gpa": final_gpa,
                "total_credits": total_credits,
                "scale_name": SCALES[scale_type]['name'],
                "subjects": subjects_data,
                "distribution": grade_distribution
            }

        # 處理反向換算請求
        elif 'reverse' in request.form:
            target_gpa = float(request.form.get('target_gpa'))
            r_scale = request.form.get('reverse_scale_type')
            estimated_score = reverse_estimate(target_gpa, r_scale)
            result = {
                "is_reverse": True,
                "target_gpa": target_gpa,
                "estimated_score": estimated_score,
                "scale_name": SCALES[r_scale]['name']
            }

    return render_template('index.html', result=result, scales=SCALES)

if __name__ == '__main__':
    app.run(debug=True)