import os,sys,time,subprocess
from pathlib import Path
base=Path(os.environ['TEMP'])/'music-report-libreoffice'/'program'
sys.path.insert(0,str(base))
import uno
from com.sun.star.beans import PropertyValue
out=Path(__file__).resolve().parent
profile=(out/'render'/'uno-profile').as_uri()
proc=subprocess.Popen([str(base/'soffice.exe'),'-env:UserInstallation='+profile,'--headless','--norestore','--nodefault','--nofirststartwizard','--accept=pipe,name=mdvnreport;urp;StarOffice.ComponentContext'],creationflags=0x08000000)
local=uno.getComponentContext()
resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
for i in range(60):
    try:
        ctx=resolver.resolve('uno:pipe,name=mdvnreport;urp;StarOffice.ComponentContext');break
    except Exception:
        time.sleep(.5)
else:raise RuntimeError('UNO connection failed')
desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
def prop(k,v):
    p=PropertyValue();p.Name=k;p.Value=v;return p
source=out/'BaoCao_Music_Discovery_Vietnam_Final_20261129.docx'
d=desktop.loadComponentFromURL(source.as_uri(),'_blank',0,(prop('Hidden',True),prop('UpdateDocMode',3)))
styles=d.getStyleFamilies().getByName('ParagraphStyles')
for name in ['Contents 1','Contents 2','Contents1','Contents2']:
    if styles.hasByName(name):
        style=styles.getByName(name)
        style.CharFontName='Times New Roman'
        style.CharHeight=11
        style.ParaTopMargin=0
        style.ParaBottomMargin=40
        spacing=uno.createUnoStruct('com.sun.star.style.LineSpacing')
        spacing.Mode=0;spacing.Height=100
        style.ParaLineSpacing=spacing
searchtitle=d.createSearchDescriptor();searchtitle.SearchString='MỤC LỤC'
title=d.findFirst(searchtitle)
if title is not None and title.getPropertySetInfo().hasPropertyByName('OutlineLevel'):
    title.OutlineLevel=0
indexes=d.getDocumentIndexes()
print('Indexes',indexes.getCount(),flush=True)
if indexes.getCount()==0:
    search=d.createSearchDescriptor()
    search.SearchString='Mục lục tự động theo tiêu đề và số trang của tài liệu.'
    target=d.findFirst(search)
    if target is None:raise RuntimeError('TOC insertion point missing')
    target.String=''
    toc=d.createInstance('com.sun.star.text.ContentIndex')
    toc.Title=''
    toc.CreateFromOutline=True
    toc.CreateFromMarks=False
    toc.Level=2
    d.Text.insertTextContent(target,toc,False)
    indexes=d.getDocumentIndexes()
    print('Created content index',flush=True)
for i in range(indexes.getCount()):indexes.getByIndex(i).update()
d.refresh()
for i in range(indexes.getCount()):indexes.getByIndex(i).update()
tocbreak=d.createSearchDescriptor()
tocbreak.SearchString='CHƯƠNG 3 KIẾN TRÚC VÀ THIẾT KẾ HỆ THỐNG'
tocentry=d.findFirst(tocbreak)
if tocentry is not None:
    tocentry.BreakType=uno.Enum('com.sun.star.style.BreakType','PAGE_BEFORE')
d.store()
d.storeToURL((out/'render'/'toc-updated.pdf').as_uri(),(prop('FilterName','writer_pdf_Export'),))
print('Saved TOC and PDF',flush=True)
d.close(True)
desktop.terminate()
proc.wait(timeout=20)
