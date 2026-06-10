import re
import json
import ast

def clean_js_object(js_text):
    # Remove JS comments
    js_text = re.sub(r'//.*', '', js_text)
    # Quote unquoted keys (e.g., key: -> "key":)
    # We look for word characters followed by colon, but not inside quotes.
    # A simple way is to match word characters followed by optional spaces and a colon
    # We should exclude urls like http:// or https://, but our file doesn't have them in these variables.
    js_text = re.compile(r'(?<=[{,])\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:').sub(r' "\1":', js_text)
    # Handle the start of the object if it doesn't have a leading comma/brace (e.g. hufs_gate: under routesByLocation)
    # Let's also do a general replacement for keys:
    # We can match any word followed by a colon if it is a key
    js_text = re.sub(r'(\b[a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'"\1":', js_text)
    # Replace single quotes with double quotes, but be careful with apostrophes.
    # In our app.js, single quotes are only used for string boundaries.
    # Let's replace 'string' with "string"
    # To do this safely, we can replace single quotes with double quotes where appropriate
    # but since it's evaluated by python ast.literal_eval, python supports both single and double quotes!
    # So we don't even need to replace single quotes!
    # We just need to replace JavaScript booleans/nulls:
    js_text = js_text.replace('true', 'True').replace('false', 'False').replace('null', 'None')
    return js_text

def extract_variable(content, var_name, is_list=False):
    # Find "const VAR_NAME = " or "let VAR_NAME = "
    pattern = r'(?:const|let)\s+' + var_name + r'\s*=\s*'
    match = re.search(pattern, content)
    if not match:
        raise ValueError(f"Variable {var_name} not found")
    
    start_idx = match.end()
    
    # We will find the matching bracket/brace
    brace_char = '[' if is_list else '{'
    close_char = ']' if is_list else '}'
    
    # Scan until we balance the braces
    brace_count = 0
    in_single_quote = False
    in_double_quote = False
    in_backtick = False
    
    end_idx = start_idx
    for i in range(start_idx, len(content)):
        char = content[i]
        
        # Handle string literals to avoid counting braces inside them
        if char == "'" and not in_double_quote and not in_backtick:
            # check if escaped
            if i > 0 and content[i-1] != '\\':
                in_single_quote = not in_single_quote
        elif char == '"' and not in_single_quote and not in_backtick:
            if i > 0 and content[i-1] != '\\':
                in_double_quote = not in_double_quote
        elif char == '`' and not in_single_quote and not in_double_quote:
            if i > 0 and content[i-1] != '\\':
                in_backtick = not in_backtick
                
        if in_single_quote or in_double_quote or in_backtick:
            continue
            
        if char == brace_char:
            brace_count += 1
        elif char == close_char:
            brace_count -= 1
            if brace_count == 0:
                end_idx = i + 1
                break
                
    js_block = content[start_idx:end_idx]
    cleaned = clean_js_object(js_block)
    
    # Evaluate as python literal
    try:
        data = ast.literal_eval(cleaned)
        return data
    except Exception as e:
        print(f"Failed to parse {var_name} with ast.literal_eval. Error: {e}")
        # Print snippet for debugging
        print(cleaned[:300])
        raise e

# Read app.js
with open('c:/Users/amyhm/OneDrive/문서/외대 2학년/기계학습/1차 과제/app.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Extract
locations = extract_variable(content, 'LOCATIONS', is_list=False)
shelter_db = extract_variable(content, 'SHELTER_DATABASE', is_list=True)
danger_zones = extract_variable(content, 'DANGER_ZONES', is_list=False)
presets = extract_variable(content, 'DISASTER_PRESETS', is_list=False)

# Let's save them into data.py
output_content = f"""# SAFESTEP V3 DATABASE (AUTOMATICALLY EXTRACTED FROM app.js)

LOCATIONS = {repr(locations)}

SHELTER_DATABASE = {repr(shelter_db)}

DANGER_ZONES = {repr(danger_zones)}

DISASTER_PRESETS = {repr(presets)}

# Safety-guideline KB (국민재난안전포털 대피요령 기반)
SAFETY_GUIDELINES = {{
    "flood": [
        "침수된 도로나 지하차도는 차량 절대 진입 금지",
        "가로등·전신주·지하층 전기 차단기 접촉 금지 (감전 예방)",
        "계단 물흐름 발생 시 신속히 최상층 또는 고지대로 이동",
        "침수 위험이 있는 지하 주차장/지하층 입구는 즉시 차수막 설치 및 진입 금지"
    ],
    "earthquake": [
        "가방이나 손으로 머리를 보호하고 낙하물(간판, 외벽 타일 등) 경계",
        "엘리베이터 사용 전면 금지, 건물 계단 복도를 통해 운동장 등 넓은 개활지로 대피",
        "지진동 정지 시 낙석 우려되는 천장산 등 산사태 위험 사면 접근 절대 피함",
        "튼튼한 탁자나 테이블 아래로 들어가 몸을 보호"
    ],
    "wildfire": [
        "문과 창문을 닫아 외부 불씨 차단하고 가스 밸브 잠그기",
        "대피 시 물에 적신 수건으로 코와 입을 가려 질식 가스 방지",
        "바람 방향을 확인하여 불길 반대편(동쪽/남쪽 대로)으로 즉시 피난",
        "산불이 주택가로 번질 경우 대피 명령에 따라 침착하게 신속히 대피"
    ],
    "snow": [
        "노약자, 임산부는 주택 비탈 골목길을 피하고 제설이 신속히 이뤄진 대로변 포장길로 이동",
        "보행 시 주머니에 손을 넣지 말고 미끄럼 방지 신발이나 아이젠 활용",
        "차량 이동 시 경사 램프 구간 결빙에 주의하고 대중교통 이용 권장",
        "외출 전 기상 상황 및 실시간 빙판길 위치 정보 사전 확인"
    ]
}}
"""

with open('c:/Users/amyhm/OneDrive/문서/외대 2학년/기계학습/1차 과제/data.py', 'w', encoding='utf-8') as f:
    f.write(output_content)

print("Successfully written data.py!")
