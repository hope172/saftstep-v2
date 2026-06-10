with open('app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for idx, line in enumerate(lines):
    line_num = idx + 1
    if 'st.write' in line or 'st.text' in line or 'st.info' in line or 'st.success' in line or 'st.error' in line or 'st.warning' in line:
        print(f"{line_num}: {line.strip()}")
