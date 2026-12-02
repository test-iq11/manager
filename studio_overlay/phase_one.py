"""Phase 1: validated draft transactions and direct preview card management."""
from pathlib import Path
import shutil
import sys

root=Path(sys.argv[1]).resolve()
overlay=Path(__file__).resolve().parent
pending={}
def replace(name,before,after):
    path=root/name
    s=pending.get(path,path.read_text(encoding='utf-8'))
    if s.count(before)!=1:
        raise SystemExit('Unexpected phase-one baseline: '+name+' / '+before[:100])
    pending[path]=s.replace(before,after,1)

p='lib/preview_mosaic_home.dart'
replace(p,'    this.customTile,\n','    this.customTile,\n    this.onLongPress,\n')
replace(p,'  final VoidCallback onTap;','  final VoidCallback onTap;\n  final VoidCallback? onLongPress;')
replace(p,"onTap: entry.onTap,\n          child:","onTap: entry.onTap, onLongPress: entry.onLongPress,\n          child:")

p='lib/section_preview.dart'
replace(p,"import 'studio_cards.dart';","import 'studio_cards.dart';\nimport 'preview_session.dart';\nimport 'preview_cards_page.dart';\nimport 'studio.dart' show CardEditor;")
replace(p,'  late Map<String, dynamic> document;','  late Map<String, dynamic> document;\n  late DraftSession session;')
replace(p,'      DesignContract.parse(jsonEncode(document));','      session=DraftSession(document);\n      document=session.document;')
replace(p,"    try{DesignContract.parse(jsonEncode(value));setState(()=>document=value);}catch(e){ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('$e')));}","""    try{if(session.apply(value))setState(()=>document=session.document);}catch(e){ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('$e')));}
  }
  void undoDraft(){if(session.canUndo)setState((){session.undo();document=session.document;});}
  void redoDraft(){if(session.canRedo)setState((){session.redo();document=session.document;});}
  Future<void> inventory() async {
    final entry=await Navigator.of(context).push<StudioEntry>(MaterialPageRoute(builder:(c)=>StudioInventoryPage(
      entries:StudioEntry.inventory(sections),onChoose:(e)=>Navigator.pop(c,e))));
    if(entry==null||!mounted)return;
    go(entry.scope);
    if(entry.display&&widget.allowEditing){await editOneTool(entry.id);}
    else if(entry.native&&entry.enabled){openNative(entry.id);}""")
replace(p,"""    final result=await editPreviewCard(context,card);if(result==null||!mounted)return;
    final next=controlCopy(document);void replace(dynamic list){if(list is! List)return;final index=list.indexWhere((e)=>e is Map&&e['id']==card['id']);if(index>=0)list[index]=result;}
    replace(next['cards']);for(final v in (next['sections'] as Map? ?? {}).values.whereType<Map>())replace(v['cards']);applyDocument(next);""","""    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>Theme(data:previewTheme,child:CardEditor(initial:card,pages:pages))));
    if(result==null||!mounted)return;
    final next=controlCopy(document);
    try{DraftElements.replace(next,result);applyDocument(next);}catch(e){ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('$e')));}""")
replace(p,"""    final items=scope=='home'?home:(section(scope)['cards'] as List? ?? []).map((e)=>Map<String,dynamic>.from(e as Map)).toList();
    final selected=await showDialog<Map<String,dynamic>>(context:context,builder:(c)=>SimpleDialog(title:const Text('اختر البطاقة للتحرير'),children:[for(final item in items)SimpleDialogOption(onPressed:()=>Navigator.pop(c,item),child:Text('${item['title']} • ${item['visible']==true?'ظاهر':'مخفي'}')),if(items.isEmpty)const Padding(padding:EdgeInsets.all(16),child:Text('لا توجد بطاقات مخصصة'))]));if(selected!=null&&mounted)await editCard(selected);""","""    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>Theme(data:previewTheme,child:PreviewCardsPage(document:document,scope:scope))));
    if(result!=null&&mounted)applyDocument(result);""")
replace(p,'if(value!=null&&mounted)setState(()=>document=value);','if(value!=null&&mounted)applyDocument(value);')
replace(p,'onTap:()=>openCard(c),customTile:','onTap:()=>openCard(c),onLongPress:widget.allowEditing?()=>editCard(c):null,customTile:')
replace(p,"onTap: () {Navigator.pop(context);openCard(c);})","onTap: () {Navigator.pop(context);openCard(c);},onLongPress:widget.allowEditing?(){Navigator.pop(context);editCard(c);}:null)")
replace(p,"actions: [Builder(builder: (c) => IconButton(tooltip: 'القائمة الجانبية'","actions: [if(widget.allowEditing)IconButton(tooltip:'فهرس العناصر',onPressed:inventory,icon:const Icon(Icons.manage_search)),Builder(builder: (c) => IconButton(tooltip: 'القائمة الجانبية'")
replace(p,"        if(scope=='home'&&widget.allowEditing)Wrap","        if(widget.allowEditing)Material(color:Theme.of(context).colorScheme.surfaceContainerHigh,child:Row(children:[IconButton(tooltip:'تراجع عن تعديل المعاينة',onPressed:session.canUndo?undoDraft:null,icon:const Icon(Icons.undo)),IconButton(tooltip:'إعادة تعديل المعاينة',onPressed:session.canRedo?redoDraft:null,icon:const Icon(Icons.redo)),Expanded(child:Text(changed?'مسودة معدلة • لم تُنشر':'وضع التحرير المباشر',maxLines:1,overflow:TextOverflow.ellipsis)),IconButton(tooltip:'إدارة البطاقات',onPressed:editCards,icon:const Icon(Icons.dashboard_customize))])),\n        if(scope=='home'&&widget.allowEditing)Wrap")

p='lib/main.dart'
replace(p,'Widget tile(IconData icon,Color color,String name,VoidCallback? action)=>Card(elevation:0,margin:EdgeInsets.zero,shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(18),side:BorderSide(color:Theme.of(context).colorScheme.outlineVariant)),','Widget tile(IconData icon,Color color,String name,VoidCallback? action)=>Card(elevation:0,color:studioTint(context,color),margin:EdgeInsets.zero,shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(20),side:BorderSide(color:color.withValues(alpha:.25))),')
replace(p,"const Text('مدرستي\\nمركز الإدارة والتحديث'","const Text('إدارة مدرستي\\nStudio'")
replace(p,"const Text('أدر الأقسام وابنِ إصداراً واحداً لجميع الأقسام.'","const Text('حرّر التصميم والوظائف، واختبر المسودة قبل النشر.'")
replace(p,"const Text('مشروع واحد · مدرستي'","const Text('مساحة المالك • تطوير آمن'")
replace(p,"child:const Text('إدارة المشروع')","child:const Text('استكشاف الأقسام')")
replace(p,"crossAxisCount:3,crossAxisSpacing:10,mainAxisSpacing:10,childAspectRatio:.85,children:","crossAxisCount:2,crossAxisSpacing:10,mainAxisSpacing:10,childAspectRatio:1.25,children:")
replace(p,"Widget panel(Widget child)=>Card(elevation:0,shape:","Widget panel(Widget child)=>Card(elevation:0,color:Theme.of(context).colorScheme.surface,shape:")
replace(p,"textTheme:base.textTheme.copyWith(titleLarge:","textTheme:base.textTheme.copyWith(titleLarge:") if False else None

for name in ['lib/preview_session.dart','lib/preview_cards_page.dart','test/preview_session_test.dart']:
    src=overlay/name
    if not src.is_file() or (root/name).exists(): raise SystemExit('Unexpected file: '+name)
for path,s in pending.items(): path.write_text(s,encoding='utf-8')
for name in ['lib/preview_session.dart','lib/preview_cards_page.dart','test/preview_session_test.dart']:
    shutil.copyfile(overlay/name,root/name)
print('Phase-one direct card editor, transactions, registered route inventory and manager visual refinements integrated.')
