"""Extend direct editing into real form, record, question and plan controls.

Existing anchors are checked before any source file is overwritten. The source
callbacks, controllers, IDs, validators and original rendering remain intact.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
pending={}
def read(name):
    if name not in pending:pending[name]=(root/name).read_text(encoding='utf-8')
    return pending[name]
def replace(name,old,new):
    s=read(name)
    if s.count(old)!=1:raise SystemExit('Detail anchor mismatch: '+name+' / '+old[:100])
    pending[name]=s.replace(old,new,1)
def imports(name):
    s=read(name)
    if "import 'package:madrasati_cards/native_element.dart';" not in s:
        replace(name,"import 'package:flutter/material.dart';","import 'package:flutter/material.dart';\nimport 'package:madrasati_cards/native_element.dart';")
def expression(name,prefix,id,title,field=False):
    matches=[l for l in read(name).splitlines() if l.lstrip().startswith(prefix)]
    if len(matches)!=1:raise SystemExit('Detail function mismatch: '+name+' / '+prefix)
    l=matches[0]
    if '=>' not in l or not l.endswith(';'):raise SystemExit('Detail expression mismatch: '+prefix)
    start=l.index('=>')+2
    replace(name,l,l[:start]+'NativeElement(id:'+id+',title:'+title+(',longPress:false' if field else '')+',child:'+l[start:-1]+');')
def line_suffix(name,prefix,expr,id,title,suffix,field=False):
    matches=[l for l in read(name).splitlines() if l.lstrip().startswith(prefix)]
    if len(matches)!=1:raise SystemExit('Detail line mismatch: '+name+' / '+prefix)
    l=matches[0]
    if l.count(expr)!=1 or not l.endswith(suffix):raise SystemExit('Detail suffix mismatch: '+name+' / '+prefix)
    start=l.index(expr);stop=len(l)-len(suffix)
    replace(name,l,l[:start]+'NativeElement(id:'+id+',title:'+title+(',longPress:false' if field else '')+',child:'+l[start:stop]+')'+l[stop:])
def wrap_exact(name,old,id,title,field=False):
    replace(name,old,'NativeElement(id:'+id+',title:'+title+(',longPress:false' if field else '')+',child:'+old+')')

# أسئلتي: original shared form functions are used by exam, bank, grades,
# printing, image, table, formula, planning and audio screens.
p='lib/native_preview/asilati/ui.dart';imports(p)
for name,kind,field in [('field','field',True),('choice','choice',True),('action','action',False)]:
    expression(p,'Widget '+name+'(',f"NativeElement.roleId('questions','{kind}',label)",'label',field)
replace(p,"padding:const EdgeInsets.only(bottom:10),child:TextFormField","padding:const EdgeInsets.only(bottom:14),child:TextFormField")
replace(p,"padding:const EdgeInsets.only(bottom:10),child:DropdownButtonFormField","padding:const EdgeInsets.only(bottom:14),child:DropdownButtonFormField")
# Original question editor: separate controls, not an overlay on the whole screen.
p='lib/native_preview/asilati/editor_widgets.dart';imports(p)
replace(p,"Widget editorButton(BuildContext c,String label,IconData icon,VoidCallback? tap,{bool compact=false}) => OutlinedButton(",
    "Widget editorButton(BuildContext c,String label,IconData icon,VoidCallback? tap,{bool compact=false}) => NativeElement(id:NativeElement.roleId('questions','editorButton',label),title:label,child:OutlinedButton(")
replace(p,"textAlign:TextAlign.center))]));","textAlign:TextAlign.center))])));")
expression(p,'Widget chip(String label,VoidCallback tap,',"NativeElement.roleId('questions','format',label)",'label')
line_suffix(p,'@override Widget build(BuildContext c)=>Column','TextField(key:',"'native/questions/questionText'","'نص السؤال'",']);',True)
p='lib/native_preview/asilati/inline_editor.dart';imports(p)
expression(p,'Widget chip(String label,VoidCallback tap)',"NativeElement.roleId('questions','inlineFormat',label)",'label')
# The inline text area remains backed by its original controller and run model.
replace(p,"TextField(key:ValueKey('question-text-","NativeElement(id:'native/questions/inlineText',title:'النص والمعادلات داخل السؤال',longPress:false,child:TextField(key:ValueKey('question-text-")
replace(p,"hintText:'اكتب نص ${widget.word} هنا...')),if(rich)","hintText:'اكتب نص ${widget.word} هنا...'))),if(rich)")

# قوائمي: assignment forms and search in the existing choice sheet.
# This is a part of main.dart, so the import added in native_elements.py applies.
p='lib/native_preview/qawaemi/choice_sheet.dart'
expression(p,'Widget text(String key,String label',"NativeElement.roleId('lists','assignmentField',key)",'label',True)
wrap_exact(p,"TextField(decoration:const InputDecoration(hintText:'بحث…',prefixIcon:Icon(Icons.search)),onChanged:(q)=>setState(()=>query=q))","'native/lists/choiceSearch'","'بحث الاختيارات'",True)
replace(p,"borderRadius:BorderRadius.circular(15),child:ListTile(shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(15))","borderRadius:BorderRadius.circular(18),child:ListTile(shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(18))")

# خطتي: the paragraph editor itself, including the actual save and restore
# actions. Repeated paragraphs share a role style independent of their content.
p='lib/native_preview/khattati/editor.dart';imports(p)
wrap_exact(p,"TextButton(\n          onPressed: () => Navigator.pop(c, fs),\n          child: const Text('حفظ'),\n        )","'native/khattati/editor/save'","'حفظ الخطة'")
wrap_exact(p,"TextFormField(\n                    initialValue: fs[i]['t'],\n                    decoration: const InputDecoration(\n                      labelText: 'عنوان الفقرة',\n                    ),\n                    onChanged: (v) => fs[i]['t'] = v,\n                  )","'native/khattati/editor/title'","'عنوان الفقرة'",True)
wrap_exact(p,"TextFormField(\n                      initialValue: fs[i]['v'],\n                      maxLines: null,\n                      decoration: const InputDecoration(labelText: 'نص الفقرة'),\n                      onChanged: (v) => fs[i]['v'] = v,\n                    )","'native/khattati/editor/body'","'نص الفقرة'",True)
replace(p,"            child: Padding(\n              padding: const EdgeInsets.all(12),\n              child: Column(\n                children: [\n                  NativeElement","            shape: RoundedRectangleBorder(borderRadius:BorderRadius.circular(22),side:BorderSide(color:Theme.of(c).colorScheme.outlineVariant)),\n            margin:const EdgeInsets.only(top:12),\n            child: Padding(\n              padding: const EdgeInsets.all(16),\n              child: Column(\n                crossAxisAlignment:CrossAxisAlignment.stretch,\n                children: [\n                  NativeElement")
# Preserve original add, restore and math element callbacks.
replace(p,"              ActionChip(\n                label: Text('+ $t'),","              NativeElement(id:NativeElement.roleId('khattati','editorAdd',t),title:t,child:ActionChip(\n                label: Text('+ $t'),")
replace(p,"              ),\n            ActionChip(\n              label: const Text('استعادة الأصل'),","              )),\n            NativeElement(id:'native/khattati/editor/restore',title:'استعادة الأصل',child:ActionChip(\n              label: const Text('استعادة الأصل'),")
replace(p,"                    setState(() => fs = widget.defaults.map(copyMap).toList());\n              },\n            ),","                    setState(() => fs = widget.defaults.map(copyMap).toList());\n              },\n            )),")
# سجلي: original data selectors and preference switches.
p='preview_modules/sajli/lib/main.dart';imports(p)
replace(p,"    return DropdownButtonFormField<T>(\n      key: ValueKey('$title/$value/${items.map((e) => e.key).join('/')}'),","    return NativeElement(id:NativeElement.roleId('records','select',title),title:title,longPress:false,child:DropdownButtonFormField<T>(\n      key: ValueKey('$title/$value/${items.map((e) => e.key).join('/')}'),")
replace(p,"        if (v != null) onChange(v);\n      },\n    );\n  }","        if (v != null) onChange(v);\n      },\n    ));\n  }")
replace(p,"        borderRadius: BorderRadius.circular(18),\n      ),\n      clipBehavior: Clip.antiAlias,\n      child: Padding(\n        padding: const EdgeInsets.all(13),","        borderRadius: BorderRadius.circular(22),\n      ),\n      clipBehavior: Clip.antiAlias,\n      child: Padding(\n        padding: const EdgeInsets.all(16),")
# المناهج: grade, subject and book reading/download actions. Never use
# book titles/record values as IDs. Keep the existing callbacks unchanged.
p='preview_modules/library/lib/user/user_library_app.dart';imports(p)
replace(p,"return _catalogCard(LibraryCatalog.name(grade),'${subjects.length} مواد · $books كتب',","return NativeElement(id:'native/library/grade',title:'بطاقة الصف',child:_catalogCard(LibraryCatalog.name(grade),'${subjects.length} مواد · $books كتب',")
replace(p,"_gradeSymbol(grade),_color(grade['color']),()=>_go('subjects',stageId:_stageId,gradeId:id));","_gradeSymbol(grade),_color(grade['color']),()=>_go('subjects',stageId:_stageId,gradeId:id)));")
replace(p,"_catalogCard(LibraryCatalog.name(subject),'${_visibleBooks(subjectId:subject['id'].toString()).length} كتب',","NativeElement(id:'native/library/subject',title:'بطاقة المادة',child:_catalogCard(LibraryCatalog.name(subject),'${_visibleBooks(subjectId:subject['id'].toString()).length} كتب',")
replace(p,"()=>_go('books',stageId:_stageId,gradeId:_gradeId,subjectId:subject['id'].toString()))]),","()=>_go('books',stageId:_stageId,gradeId:_gradeId,subjectId:subject['id'].toString())))]),")
replace(p,"Expanded(child: FilledButton(style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), backgroundColor: const Color(0xff336f9b), minimumSize: const Size(0, 32)), onPressed: () => _read(book), child: const Text('قراءة', style: TextStyle(fontSize: 11))))","Expanded(child: NativeElement(id:'native/library/readBook',title:'قراءة الكتاب',child:FilledButton(style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), backgroundColor: const Color(0xff336f9b), minimumSize: const Size(0, 36)), onPressed: () => _read(book), child: const Text('قراءة', style: TextStyle(fontSize: 11)))))")
replace(p,"Expanded(child: OutlinedButton(style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), minimumSize: const Size(0, 32)), onPressed: valid ? () => _download(book) : null, child: const Text('حفظ', style: TextStyle(fontSize: 11))))","Expanded(child: NativeElement(id:'native/library/downloadBook',title:'حفظ الكتاب',child:OutlinedButton(style: OutlinedButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 4), minimumSize: const Size(0, 36)), onPressed: valid ? () => _download(book) : null, child: const Text('حفظ', style: TextStyle(fontSize: 11)))))")
# جدولي: keep original day choices, table and scrolling; wrap the controls,
# not individual timetable data cells.
p='lib/native_preview/schedule_lab.dart';imports(p)
wrap_exact(p,"FilterChip(label:Text(demoDays[i]),selected:days.contains(i),onSelected:busy?null:(v)=>change((){if(v){days.add(i);}else if(days.length>1){days.remove(i);}}))","'native/schedule/day/'+i.toString()","demoDays[i]")
# Persist only after all checked anchors have matched.
for name,s in pending.items():(root/name).write_text(s,encoding='utf-8')
print('Original internal form, question, plan, catalog and schedule controls registered.')
