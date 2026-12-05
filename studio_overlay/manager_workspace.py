"""Connect the manager directory and card geometry to the assembled Flutter project."""
import json
import re
from pathlib import Path
from shutil import copyfile


def update(path, edits):
    source = path.read_text()
    for before, after in edits:
        if source.count(before) != 1:
            raise ValueError(f'{path}: expected one match for {before[:90]}')
        source = source.replace(before, after)
    path.write_text(source)


def add_explicit_sites(project):
    # Hand-wrapped controls use semantic IDs. Include them alongside the generated
    # hash-based sites without changing the IDs understood by existing drafts.
    catalog = project / 'lib/native_preview/native_site_catalog.dart'
    source = catalog.read_text()
    known = set(re.findall(r'^  "(native/[^"]+)":', source, re.M))
    sites = {}
    routes = set()
    pattern = re.compile(r"""\bNativeElement\(\s*id:\s*['"](native/[A-Za-z0-9_:/-]+)['"]\s*,\s*title:\s*(['"])([^'"\n$]+)\2""")
    for folder in ('lib/native_preview', 'preview_modules/sajli/lib', 'preview_modules/library/lib/user'):
        for path in sorted((project / folder).rglob('*.dart')):
            data = path.read_text()
            for match in pattern.finditer(data):
                key = match[1]
                if key in known:
                    continue
                line = data.count('\n', 0, match.start()) + 1
                sites[key] = f'{match[3]} · {path.name}:{line}'
                if re.match(r',\s*child:\s*(FilledButton|TextButton|OutlinedButton|ElevatedButton|IconButton|ListTile|FloatingActionButton)\b', data[match.end():]):
                    routes.add(key)
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    new_sites = ''.join(f'  {quote(k)}:{quote(v)},\n' for k, v in sorted(sites.items()))
    new_routes = ''.join(f'  {quote(k)},\n' for k in sorted(routes))
    marker = '};\nconst nativeRedirectableSites=<String>{\n'
    update(catalog, [(marker, new_sites + marker + new_routes)])


def install(project):
    add_explicit_sites(project)
    overlay = Path(__file__).parent
    lib = project / 'lib'
    copyfile(overlay / 'lib/manager_directory.dart', lib / 'manager_directory.dart')
    copyfile(overlay / 'test/manager_directory_test.dart', project / 'test/manager_directory_test.dart')
    main = lib / 'main.dart'
    home = next(s for s in main.read_text().splitlines() if s.startswith(' Widget home(){'))
    summary = home[home.index("panel(Row(children:[statusLine"):home.index(",title('أقسام مدرستي')")]
    activity = home[home.index("title('آخر النشاطات')"):]
    update(main, [
        ("import 'studio_cards.dart';", "import 'studio_cards.dart';\nimport 'manager_directory.dart';\nimport 'function_config.dart';"),
        (home, """ Future<void> openDirectory() async {
   try {
     final raw = await prefs.getString('studio_v2_$src');
     final draft = raw == null ? <String,dynamic>{'cards':designCards} : jsonDecode(raw) as Map;
     final entries = managerDirectory(draft);
     if (!mounted) return;
     final entry = await Navigator.push<ManagerEntry>(context, MaterialPageRoute(builder: (_) => ManagerDirectory(entries: entries)));
     if (!mounted || entry == null) return;
     if (entry.kind == ManagerKind.tool && !FunctionConfig.registry[entry.scope]!.containsKey(entry.id)) {
       await openNativeAction('${entry.scope}/${entry.id}');
     } else {
       await openStudio('design', scope:entry.scope, entry:entry);
     }
   } catch (error) { tell('تعذر فتح دليل المسودة: $error'); }
 }
 Widget home(){
   final published=releases.where((r)=>r['draft']!=true&&r['prerelease']!=true).toList();
   return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
     ManagerOverview(search:openDirectory,openSection:(scope)=>openStudio('design',scope:scope)),
     title('إدارة المسودة'),
     ListTile(leading:const Icon(Icons.dashboard_customize_outlined),title:const Text('بطاقات الصفحة الرئيسية'),subtitle:Text('${designCards.length} بطاقة في المسودة'),trailing:const Icon(Icons.chevron_left),onTap:()=>openStudio('design',scope:'home')),
     title('أدوات المدير'),studioGrid(),title('حالة المشروع'),""" + summary + ',' + activity),
        ("openStudio(String mode,{String? scope})", "openStudio(String mode,{String? scope,ManagerEntry? entry})"),
        ("StudioPage(mode:mode,initialScope:scope,", "StudioPage(mode:mode,initialScope:scope,initialEntry:entry,"),
    ])
    update(lib / 'studio.dart', [
        ("import 'card_geometry.dart';", "import 'card_geometry.dart';\nimport 'manager_directory.dart';"),
        ('this.modules,this.initialScope});', 'this.modules,this.initialScope,this.initialEntry});\n final ManagerEntry? initialEntry;'),
        ("bool busy=false,loaded=false;", "bool busy=false,loaded=false,restoreFailed=false;"),
        ("catch(e){result='تعذر استعادة المسودة: $e';}if(mounted)setState(()=>loaded=true);}",
         """catch(e){restoreFailed=true;result='تعذر استعادة المسودة: $e';}
   if(!mounted)return;
   setState(()=>loaded=true);
   final entry=widget.initialEntry;
   if(!restoreFailed && entry!=null){
     WidgetsBinding.instance.addPostFrameCallback((_){
       if(!mounted)return;
       switch(entry.kind){
         case ManagerKind.section: break;
         case ManagerKind.tool: editFunctions(initialId:entry.id);
         case ManagerKind.element: advancedDesign(initialElementId:entry.id);
         case ManagerKind.card:
           final index=rows.indexWhere((card)=>card['id']==entry.id);
           if(index>=0)edit(index);
       }
     });
   }
 }"""),
        ('void flush(){final raw=payload', 'void flush(){if(restoreFailed)return;final raw=payload'),
        ("CircularProgressIndicator()):ListView(padding:const EdgeInsets.all(16),children:[if(busy)",
         "CircularProgressIndicator()):restoreFailed && widget.mode!='backup'?Center(child:Text(result)):ListView(padding:const EdgeInsets.all(16),children:[if(busy)"),
        ('Future<void> editFunctions() async', 'Future<void> editFunctions({String? initialId}) async'),
        ('SectionControlEditor(scope:chosen,initial:', 'SectionControlEditor(scope:chosen,initialId:initialId,singleTool:initialId!=null,initial:'),
        ('Future<void> advancedDesign()async', 'Future<void> advancedDesign({String? initialElementId})async'),
        ('AppearanceEditor(document:copyMap', 'AppearanceEditor(initialElementId:initialElementId,document:copyMap'),
    ])
    update(lib / 'appearance_editor.dart', [
        ("this.repo='',this.branch='main'});", "this.repo='',this.branch='main',this.initialElementId});\n  final String? initialElementId;"),
        ('scope:widget.scope,settings:sectionSettings', 'scope:widget.scope,initialElementId:widget.initialElementId,settings:sectionSettings'),
    ])
    update(lib / 'native_preview/native_section.dart', [
        ('this.toolId,this.libraryDraft','this.toolId,this.initialElementId,this.libraryDraft'),
        ('final String? toolId;', 'final String? toolId, initialElementId;'),
        ('  @override void dispose(){if(widget.sharedEditor', """  @override
  void initState(){
    super.initState();
    final id = widget.initialElementId;
    if(id == null || !id.startsWith('native/${widget.scope}/') || !nativeSiteCatalog.containsKey(id))return;
    WidgetsBinding.instance.addPostFrameCallback((_){
      if(!mounted || !editor.editable)return;
      NativeElement(id:id,title:nativeSiteCatalog[id]!,child:const SizedBox.shrink(),
          redirectable:nativeRedirectableSites.contains(id)).edit(context,editor);
    });
  }
  @override void dispose(){if(widget.sharedEditor"""),
    ])
    update(lib / 'appearance_design.dart', [
        ("cardStyleKeys={'color','icon','shape'}","cardStyleKeys={'color','icon','shape','geometry'}"),
        ('=>{for(final k in cardStyleKeys)if(card[k]!=null)k:card[k]};', '=>clone({for(final k in cardStyleKeys)if(card[k]!=null)k:card[k]});'),
        ('{for(final k in cardStyleKeys){card.remove(k);if(style.containsKey(k))card[k]=style[k];}}',
         '{final values=cardStyle(style);for(final k in cardStyleKeys){card.remove(k);if(values.containsKey(k))card[k]=values[k];}}'),
        ("throw const FormatException('تصميم أصلي غير صالح');}", "throw const FormatException('تصميم أصلي غير صالح');CardGeometry.validate(v['geometry']);}"),
        ("raw.length>600)throw const FormatException('خصائص العناصر", "raw.length>NativeElementController.maxElements)throw const FormatException('خصائص العناصر"),
    ])
    update(project / 'preview_modules/card_settings/lib/native_element.dart', [
        ('class NativeElementController extends ChangeNotifier {', 'class NativeElementController extends ChangeNotifier {\n  static const maxElements=4096;\n  static bool cardGeometrySupported(String id)=>id.contains("/card/")||const {"native/khattati/lesson","native/library/stage","native/library/grade","native/library/subject","native/notifications/lesson"}.contains(id);' ),
        ("changes.length>600)throw const FormatException('حدد ٦٠٠ عنصر أو أقل في العملية الواحدة')", "changes.length>maxElements)throw const FormatException('تجاوز عدد العناصر الحد المسموح')"),
        ('next.length>600','next.length>maxElements'),
        ("changes[id]=reset?{if(existing.containsKey('destination'))'destination':existing['destination'],if(existing.containsKey('actions'))'actions':existing['actions']}:pasteVisual(existing);",
         """final next=reset?{for(final k in ['destination','actions','hidden','order',...NativeLiteralStyle.keys])if(existing.containsKey(k))k:existing[k]}:pasteVisual(existing);
      if(!NativeElementController.cardGeometrySupported(id))next.remove('geometry');
      changes[id]=next;"""),
        ("if(id.contains('/card/'))geometryControls()", "if(NativeElementController.cardGeometrySupported(id))geometryControls()"),
        ('final next=c.pasteVisual(draft);draft..clear()' , "final next=c.pasteVisual(draft);if(!NativeElementController.cardGeometrySupported(id))next.remove('geometry');draft..clear()"),
    ])
    update(lib / 'section_preview.dart', [
        ("MosaicEntry(section:c['id'] as String,shape:", "MosaicEntry(section:c['id'] as String,geometry:c['geometry'] as Map?,shape:"),
    ])
    update(lib / 'preview_mosaic_home.dart', [
        ("import 'preview_unified_visuals.dart';","import 'card_geometry.dart';\nimport 'preview_unified_visuals.dart';"),
        ('    this.customTile,','    this.customTile,\n    this.geometry,'),
        ('  final Widget? customTile;', '  final Widget? customTile;\n  final Map? geometry;'),
        ('      final rows=<List<int>>[];', """      bool fullRow(MosaicEntry entry) => entry.shape=='hero' || entry.shape=='list' ||
          (entry.geometry!=null && (entry.geometry!['width'] as num? ?? 180) > (gridWidth-gap)/2);
      final rows=<List<int>>[];"""),
        ("if(entries[i].shape=='hero'||entries[i].shape=='list')", 'if(fullRow(entries[i]))'),
        ("entries[rows.last.first].shape!='hero'&&entries[rows.last.first].shape!='list'", '!fullRow(entries[rows.last.first])'),
        ('if(entry.customTile!=null)return entry.customTile!;', "Widget fit(Widget tile)=>CardGeometry.wrap({'geometry':entry.geometry},tile);\n    if(entry.customTile!=null)return fit(entry.customTile!);"),
        ('return shadowed; // Do not access personal card-size preferences in preview.', 'return fit(shadowed);'),
    ])
    update(lib / 'studio.dart', [
        ("\n   await prefs.setString('${key}_backup',payload);", """
   final previous=await prefs.getString(key);
   await prefs.setString('${key}_backup',previous??payload);"""),
        ("change(()=>decode(raw));timer?.cancel();flush();await writes;message('تمت استعادة التصميم", "change((){decode(raw);restoreFailed=false;});timer?.cancel();flush();await writes;message('تمت استعادة التصميم"),
        ('size>262144+BackupCipher.overhead', 'size>DesignContract.maxLocalBytes+BackupCipher.overhead'),
        ('bytes.length>262144+BackupCipher.overhead', 'bytes.length>DesignContract.maxLocalBytes+BackupCipher.overhead'),
    ])
    update(lib / 'design_contract.dart', [
        ('  static Map<String,dynamic> parse(String raw) {', '''  static const maxLocalBytes = 2 * 1024 * 1024;
  static const maxSharedBytes = 256 * 1024;
  static Map<String,dynamic> parse(String raw) {'''),
        ("if(utf8.encode(raw).length>262144)", "final bytes=utf8.encode(raw).length;\n    if(bytes>maxLocalBytes)"),
        ("final d=Map<String,dynamic>.from(decoded);\n    migrateLegacy(d);", """final d=Map<String,dynamic>.from(decoded);
    if(bytes>maxSharedBytes){
      final shared=Map.of(d)..remove('elementAppearance');
      if(!d.containsKey('elementAppearance') || utf8.encode(jsonEncode(shared)).length>maxSharedBytes){
        throw const FormatException('حجم إعدادات التصميم كبير');
      }
    }
    migrateLegacy(d);"""),
    ])
    test_source = overlay / 'device_test'
    (project / 'test_driver').mkdir(exist_ok=True)
    (project / 'integration_test').mkdir(exist_ok=True)
    for name, destination in [('migration_test.dart','integration_test'),
                              ('migration_driver.dart','test_driver'),
                              ('database_fixture.py','tools')]:
        copyfile(test_source / name, project / destination / name)
    update(project / 'pubspec.yaml', [
        ('dev_dependencies:\n', 'dev_dependencies:\n  integration_test:\n    sdk: flutter\n'),
    ])
    from device_test.database_fixture import prepare
    prepare(project)
