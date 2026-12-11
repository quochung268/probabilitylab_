#!/usr/bin/env python3
"""Tạo một gói ảnh đề duy nhất từ ebook mà bạn có quyền sử dụng, ngay trên máy."""
import argparse, base64, hashlib, json, re, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf',nargs='?',type=Path)
    args=parser.parse_args()
    try: import fitz
    except ImportError: raise SystemExit('Cần PyMuPDF: python -m pip install pymupdf')
    html=(ROOT/'index.html').read_text(encoding='utf-8')
    data=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',html,re.S).group(1))
    sha=data['sha256']
    candidates=[args.pdf] if args.pdf else list(ROOT.glob('*.pdf'))
    pdf=next((p for p in candidates if p and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==sha),None)
    if pdf is None: raise SystemExit('Không tìm thấy ebook đúng phiên bản. Đặt PDF gốc cạnh index.html hoặc truyền đường dẫn PDF.')
    clips={}; count=0
    with fitz.open(pdf) as doc:
        if len(doc)!=71: raise SystemExit('Sai số trang')
        for q in data['questions']:
            rects=q.get('rects') or [[pg,68,y0,573,y1] for pg,y0,y1 in q['clips']]
            if len(rects)!=len(q['clips']): raise ValueError(q['id'])
            arr=[]
            for pg,x0,y0,x1,y1 in rects:
                page=doc[pg-1]; rect=fitz.Rect(x0,y0,x1,y1)&page.rect
                if rect.is_empty: raise ValueError(q['id'])
                pix=page.get_pixmap(matrix=fitz.Matrix(2.2,2.2),clip=rect,alpha=False)
                arr.append('data:image/png;base64,'+base64.b64encode(pix.tobytes('png')).decode('ascii'));count+=1
            clips[q['id']]=arr
    tmp=ROOT/'questions.js.tmp'
    tmp.write_text('window.PROBABILITY_QUESTIONS='+json.dumps({'sha256':sha,'clips':clips},separators=(',',':'))+';\n',encoding='utf-8')
    os.replace(tmp,ROOT/'questions.js')
    print(f'Đã tạo questions.js: {len(clips)} câu, {count} vùng ảnh. Mở index.html trực tiếp, không cần PDF khi học.')
if __name__=='__main__':main()
