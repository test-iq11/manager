"""Reconcile every registered source-site with expanded source."""
from pathlib import Path
import json,re,shutil,sys
root=Path(sys.argv[1]).resolve()
overlay=Path(__file__).resolve().parent
report=json.loads((root/'PHASE-ONE-SOURCE-INVENTORY.json').read_text(encoding='utf-8'))
catalog=(root/'lib/native_preview/native_site_catalog.dart').read_text(encoding='utf-8')
ids=re.findall(r'"(native/[^"]+/site/[a-f0-9]{16}(?:/\d+)?)":',catalog)
assert len(ids)==len(set(ids))==report['registeredSites'], 'Catalog IDs differ from source inventory'
counts={}
for entry in report['files']:
    source=(root/entry['source']).read_text(encoding='utf-8')
    found=re.findall(r'NativeElement\(id:"(native/[^"]+/site/[a-f0-9]{16}(?:/\d+)?)"',source)
    assert len(found)==entry['newSites'], 'Source-site mismatch: '+entry['source']
    for id in found:
        assert id in ids and id not in counts, 'Duplicate/missing source ID: '+id
        counts[id]=entry['source']
assert set(counts)==set(ids),'Unmatched source sites'
scopes={'schedule':['lib/native_preview/schedule_lab.dart'],'notifications':['lib/native_preview/bell_lab.dart','lib/native_preview/bell'],'schoolTools':['lib/native_preview/teacher_hub.dart'],'questions':['lib/native_preview/asilati'],'lists':['lib/native_preview/qawaemi'],'khattati':['lib/native_preview/khattati'],'records':['preview_modules/sajli/lib'],'library':['preview_modules/library/lib/user']}
audit={}
for scope,paths in scopes.items():
    rows=[]
    for path in paths:
        folder=root/path
        files=sorted(folder.rglob('*.dart')) if folder.is_dir() else [folder]
        for p in files:
            source=p.read_text(encoding='utf-8')
            rel=p.relative_to(root).as_posix()
            classes=re.findall(r'\bclass\s+(\w+)(?:<[^>]+>)?\s+extends\s+(?:StatefulWidget|StatelessWidget)\b',source)
            sites=[i for i,owner in counts.items() if owner==rel]
            rows.append({'source':rel,'widgetClasses':classes,'registeredSourceSites':sites,'explicitButtonStyleFrom':source.count('.styleFrom('),'customPaintSites':len(re.findall(r'\bCustomPaint\s*\(',source)),'status':'static audit only; explicit style and custom drawing require visual verification'})
    audit[scope]=rows
assert sum(len(r['registeredSourceSites']) for rows in audit.values() for r in rows)==len(ids)
p=root/'lib/section_preview.dart'
source=p.read_text(encoding='utf-8')
before="next['elementAppearance']=AppearanceDesign.readElements(value);applyDocument(next);"
after="next['elementAppearance']=AppearanceDesign.readElements(value);if(!mounted)throw StateError('أغلقت المعاينة');if(session.apply(next))setState(()=>document=session.document);"
assert source.count(before)==1,'Native draft transaction anchor changed'
p.write_text(source.replace(before,after,1),encoding='utf-8')
out={'sourceSitesVerified':len(ids),'files':sum(len(v) for v in audit.values()),'widgetClasses':sum(len(r['widgetClasses']) for rows in audit.values() for r in rows),'sections':audit,'limits':['Not a visual/device audit of all screens','Nested controls under explicit wrappers, custom drawings and explicit styles need individual review','Route inventory is not proof of all actions']}
(root/'PHASE-ONE-INDIVIDUAL-AUDIT.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
for scope,rows in audit.items():
    print('AUDIT_SOURCE',scope,'files=',len(rows),'widget_classes=',sum(len(r['widgetClasses']) for r in rows),'verified_sites=',sum(len(r['registeredSourceSites']) for r in rows),'explicit_button_styles=',sum(r['explicitButtonStyleFrom'] for r in rows),'custom_paint=',sum(r['customPaintSites'] for r in rows))
print('AUDIT_SOURCE_TOTAL',out['files'],out['widgetClasses'],out['sourceSitesVerified'])
# A bundled preview must not open persistent platform storage merely to
# construct a screen. Lazily create the real services only when used.
library=root/'preview_modules/library/lib/user/user_library_app.dart'
source=library.read_text(encoding='utf-8')
for before,after in [
    ('  final _repository = LibraryRepository();','  late final _repository = LibraryRepository();'),
    ('  final _downloads = DownloadedBooks();','  late final _downloads = DownloadedBooks();'),
]:
    assert source.count(before)==1,'Library service anchor changed: '+before
    source=source.replace(before,after,1)
library.write_text(source,encoding='utf-8')
dest=root/'test/native_individual_audit_test.dart'
assert not dest.exists()
shutil.copyfile(overlay/'test/native_individual_audit_test.dart',dest)
