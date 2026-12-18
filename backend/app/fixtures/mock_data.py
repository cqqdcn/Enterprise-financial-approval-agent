from __future__ import annotations

MOCK_EMPLOYEES = [
    {
        'user_id': 'u1001', 'tenant_id': 'tenant-demo', 'name': '张伟',
        'employee_level': 'P6', 'department_id': 'dept-sales', 'department_name': '销售部'
    },
    {
        'user_id': 'u2001', 'tenant_id': 'tenant-demo', 'name': '李敏',
        'employee_level': 'P7', 'department_id': 'dept-rd', 'department_name': '研发部'
    },
]

MOCK_BUDGETS = [
    {
        'tenant_id': 'tenant-demo', 'department_id': 'dept-sales', 'cost_center': 'travel',
        'total_amount': 100000, 'used_amount': 42000,
    },
    {
        'tenant_id': 'tenant-demo', 'department_id': 'dept-sales', 'cost_center': 'training',
        'total_amount': 20000, 'used_amount': 12000,
    },
    {
        'tenant_id': 'tenant-demo', 'department_id': 'dept-sales', 'cost_center': 'entertainment',
        'total_amount': 30000, 'used_amount': 9000,
    },
]

MOCK_POLICIES = [
    {
        'policy_key': 'travel-hotel-v3', 'title': '差旅管理制度 V3 - 住宿', 'category': 'travel',
        'expense_type': 'hotel', 'version': 'travel-v3', 'effective_from': '2026-01-01', 'status': 'active',
        'content': 'P6及以下员工在一线城市住宿标准为600元/晚；P7为800元/晚。超过标准需要部门负责人和财务负责人双审批，并填写超标说明。',
        'metadata': {'city_level': 'tier1', 'levels': ['P1','P2','P3','P4','P5','P6','P7']},
    },
    {
        'policy_key': 'travel-transport-v2', 'title': '差旅管理制度 V2 - 交通', 'category': 'travel',
        'expense_type': 'transport', 'version': 'travel-v2', 'effective_from': '2025-07-01', 'status': 'active',
        'content': '市内交通单笔200元以内且票据完整可走简化审批；跨城交通需关联有效出差申请。',
        'metadata': {'single_limit': 200},
    },
    {
        'policy_key': 'training-v4', 'title': '培训费用管理制度 V4', 'category': 'training',
        'expense_type': 'training', 'version': 'training-v4', 'effective_from': '2026-03-01', 'status': 'active',
        'content': '培训费必须占用培训预算。单笔10000元及以上，需要部门负责人、财务负责人和VP审批。预算不足时不得自动提交财务系统。',
        'metadata': {'vp_threshold': 10000},
    },
    {
        'policy_key': 'entertainment-v5', 'title': '业务招待制度 V5', 'category': 'entertainment',
        'expense_type': 'entertainment', 'version': 'entertainment-v5', 'effective_from': '2026-02-01', 'status': 'active',
        'content': '业务招待需填写客户名称和业务目的；单笔超过3000元需财务负责人审批。重复票据、异常供应商或材料缺失需人工复核。',
        'metadata': {'finance_threshold': 3000},
    },
]

MOCK_INVOICES = {
    'hotel_over_limit': {
        'invoice_code': 'INV-HOTEL-680', 'invoice_type': 'hotel', 'seller_name': '上海星河酒店',
        'buyer_name': '某科技有限公司', 'amount': 680.0, 'tax_amount': 38.49,
        'invoice_date': '2026-09-08', 'city': '上海', 'file_hash': 'hash-hotel-680',
        'source_file': 'hotel_shanghai_680.png',
    },
    'taxi_low_risk': {
        'invoice_code': 'INV-TAXI-086', 'invoice_type': 'transport', 'seller_name': '上海城市出行',
        'buyer_name': '某科技有限公司', 'amount': 86.0, 'tax_amount': 2.43,
        'invoice_date': '2026-09-09', 'city': '上海', 'file_hash': 'hash-taxi-086',
        'source_file': 'taxi_86.png',
    },
    'duplicate_entertainment': {
        'invoice_code': 'INV-ENT-3200', 'invoice_type': 'entertainment', 'seller_name': '上海江景餐饮',
        'buyer_name': '某科技有限公司', 'amount': 3200.0, 'tax_amount': 90.57,
        'invoice_date': '2026-09-05', 'city': '上海', 'file_hash': 'hash-ent-3200',
        'source_file': 'entertainment_3200.png',
    },
    'training_budget_shortage': {
        'invoice_code': 'INV-TRAIN-12000', 'invoice_type': 'training', 'seller_name': '前沿技术学院',
        'buyer_name': '某科技有限公司', 'amount': 12000.0, 'tax_amount': 679.25,
        'invoice_date': '2026-09-10', 'city': '北京', 'file_hash': 'hash-training-12000',
        'source_file': 'training_12000.png',
    },
}

MOCK_EXPENSE_CASES = [
    {
        'case_key': 'hotel_over_limit',
        'title': '上海酒店超标 680 元',
        'description': '上周去上海拜访客户，酒店一晚680元，帮我报销。',
        'expense_type': 'hotel', 'city': '上海', 'cost_center': 'travel',
        'required_documents': ['travel_application'],
        'provided_documents': ['travel_application'],
        'invoice': MOCK_INVOICES['hotel_over_limit'],
    },
    {
        'case_key': 'taxi_low_risk',
        'title': '低金额打车 86 元',
        'description': '客户拜访结束打车回公司，86元。',
        'expense_type': 'transport', 'city': '上海', 'cost_center': 'travel',
        'required_documents': [], 'provided_documents': [],
        'invoice': MOCK_INVOICES['taxi_low_risk'],
    },
    {
        'case_key': 'duplicate_entertainment',
        'title': '重复招待费发票 3200 元',
        'description': '客户晚餐招待，3200元。',
        'expense_type': 'entertainment', 'city': '上海', 'cost_center': 'entertainment',
        'required_documents': ['customer_name'], 'provided_documents': ['customer_name'],
        'invoice': MOCK_INVOICES['duplicate_entertainment'],
    },
    {
        'case_key': 'training_budget_shortage',
        'title': '培训费 12000 元预算不足',
        'description': '报名AI高级培训课程，费用12000元。',
        'expense_type': 'training', 'city': '北京', 'cost_center': 'training',
        'required_documents': ['training_approval'], 'provided_documents': ['training_approval'],
        'invoice': MOCK_INVOICES['training_budget_shortage'],
    },
]
