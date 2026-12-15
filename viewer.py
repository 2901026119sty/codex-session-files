import base64
import io
import re
import zipfile
from xml.etree import ElementTree
from PIL import Image, ImageOps

def image_result(image, small):
    limit = 144 if small else 1800
    image.thumbnail((limit, limit))
    image = ImageOps.exif_transpose(image)
    buf = io.BytesIO()
    image.convert("RGBA").save(buf, "WEBP", quality=86)
    return {"src":"data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()}

def office(path, ext, page):
    if ext == 'xlsx':
        import openpyxl
        book = openpyxl.load_workbook(path,read_only=True,data_only=True,keep_links=False)
        try:
            sheet = book.worksheets[page]
            rows = sheet.iter_rows(max_row=min(sheet.max_row or 300,300),max_col=min(sheet.max_column or 30,30),values_only=True)
            return {"text":sheet.title+'\n\n'+'\n'.join('\t'.join('' if cell is None else str(cell)[:250] for cell in row) for row in rows)[:150000],"pages":len(book.worksheets),"note":"工作表预览 · 最多 300 行 × 30 列"}
        finally:
            book.close()
    with zipfile.ZipFile(path) as archive:
        names = ['word/document.xml'] if ext=='docx' else sorted(
            (s for s in archive.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',s)),
            key=lambda s:int(re.search(r'\d+',s)[0]))
        info=archive.getinfo(names[page])
        if info.file_size>24000000:raise ValueError('文档太大，请定位原文件')
        root=ElementTree.fromstring(archive.read(info))
        lines=[''.join(t.text or '' for t in p.iter() if t.tag.endswith('}t')) for p in root.iter() if p.tag.endswith('}p')]
        text='\n'.join(lines).strip()
        return {"text":text[:180000] or '本页没有可提取的文字',"pages":len(names),"note":"正文预览 · 不含原版式和插图"+(' · 内容已截断' if len(text)>180000 else '')}

def preview(path, item, small=False, page=0):
    ext=item['ext']
    if ext in ('pdf','svg'):
        import pymupdf
        with pymupdf.open(str(path)) as doc:
            sheet=doc[page]
            scale=(144 if small else 1800)/max(sheet.rect.width,sheet.rect.height)
            pix=sheet.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False)
            return dict(image_result(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),small),pages=len(doc))
    if item['image']:
        with Image.open(path) as img:
            if img.width*img.height>80000000:raise ValueError('图片过大，请定位原文件')
            return image_result(img,small)
    if ext in ('docx','pptx','xlsx'):return office(path,ext,page)
    if ext not in 'md mdx txt json jsonl yaml yml xml toml ini log sql py pyw js jsx ts tsx css scss vue java c cpp h cs go rs bat cmd ps1 sh mjs cjs ipynb cfg swift kt php rb html htm csv rst tex'.split():
        raise ValueError('当前格式暂不支持预览，可点击定位')
    with path.open('rb') as f:raw=f.read(180001)
    try:text=raw[:180000].decode('utf-8-sig')
    except UnicodeError:text=raw[:180000].decode('gb18030','replace')
    return {'text':text,'note':'仅显示前 180 KB' if len(raw)>180000 else ''}

if __name__=='__main__':
    import sys,json,os
    from pathlib import Path
    output=os.fdopen(os.dup(1),'wb')
    os.dup2(2,1)
    try:
        path,item,small,page=json.loads(sys.stdin.buffer.readline())
        data=preview(Path(path),item,small,page)
    except Exception:
        data={'error':True}
    output.write(json.dumps(data,ensure_ascii=True).encode('ascii'))
    output.close()
