import sys

with open('app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

with open('scratch/check_html_out.txt', 'w', encoding='utf-8') as out:
    for idx, line in enumerate(lines):
        line_num = idx + 1
        if 'st.markdown' in line or 'st.write' in line or 'st.chat_message' in line:
            out.write(f"{line_num}: {line.strip()}\n")
