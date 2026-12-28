from pathlib import Path
p=Path(__file__).with_name('build.py');t=p.read_text('utf-8')
i=t.index('LINES = (');j=t.index('U+2029.")',i)+len('U+2029.")')
b=t[i:j];t=t[:i]+t[j:];t=t.replace('\nE = {}\n','\n'+b+'\n\nE = {}\n',1)
p.write_bytes(t.encode())
