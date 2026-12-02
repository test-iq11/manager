import 'dart:convert';
import 'appearance_design.dart';
import 'design_contract.dart';
import 'function_config.dart';
import 'native_actions.dart';

/// Draft transactions use the same contract as Studio. Failed edits are atomic.
class DraftSession {
  DraftSession(Map source) : _current = _validated(source);
  String _current;
  final _past = <String>[], _future = <String>[];
  static String _validated(Map source) {
    final raw = jsonEncode(source);
    final parsed = DesignContract.parse(raw);
    AppearanceDesign.validateLocal(parsed);
    return jsonEncode(parsed);
  }
  Map<String,dynamic> get document => Map<String,dynamic>.from(jsonDecode(_current) as Map);
  bool get canUndo => _past.isNotEmpty;
  bool get canRedo => _future.isNotEmpty;
  bool apply(Map source) {
    final next = _validated(source);
    if (next == _current) return false;
    _past.add(_current);
    if (_past.length > 100) _past.removeAt(0);
    _current = next;
    _future.clear();
    return true;
  }
  void undo() { if (!canUndo) return; _future.add(_current); _current = _past.removeLast(); }
  void redo() { if (!canRedo) return; _past.add(_current); _current = _future.removeLast(); }
}

/// Stable identifiers, scoped cards and validated operations on the real draft.
class DraftElements {
  static List cards(Map doc,String scope) {
    if (scope == 'home') return doc['cards'] as List;
    if (!DesignContract.nativeTargets.contains(scope)) throw const FormatException('قسم غير صالح');
    final sections = doc.putIfAbsent('sections',()=> <String,dynamic>{}) as Map;
    final section = sections.putIfAbsent(scope,()=> <String,dynamic>{}) as Map;
    return section.putIfAbsent('cards',()=> <dynamic>[]) as List;
  }
  static Map<String,dynamic> clone(Map input) => Map<String,dynamic>.from(jsonDecode(jsonEncode(input)) as Map);
  static List<Map> allCards(Map doc) => [
    ...(doc['cards'] as List).whereType<Map>(),
    for (final section in (doc['sections'] as Map? ?? {}).values.whereType<Map>())
      ...(section['cards'] as List? ?? []).whereType<Map>(),
  ];
  static void replace(Map doc,Map card) {
    final matches = allCards(doc).where((r)=>r['id']==card['id']).toList();
    if(matches.length!=1) throw const FormatException('معرّف البطاقة غير متاح أو مكرر');
    final target = matches.single;
    target..clear()..addAll(clone(card));
  }
  static String newId(Map doc) {
    final ids=allCards(doc).map((e)=>e['id']).toSet();
    for (var i=1;;i++) { final id='studio_card_$i'; if(!ids.contains(id)) return id; }
  }
  static Map<String,dynamic> blank(Map doc) => {
    'id':newId(doc),'title':'بطاقة جديدة','description':'','color':'#22977e',
    'icon':'apps','visible':false,'drawer':false,'target':'none','shape':'rectangle',
  };
  static void duplicate(Map doc,String scope,String id) {
    final list=cards(doc,scope);
    final index=list.indexWhere((e)=>e is Map&&e['id']==id);
    if(index<0)throw const FormatException('البطاقة غير موجودة');
    final original=list[index] as Map;
    if(original['localSource']!=null||original['replacementOf']!=null||original['sourceInspection']!=null||original['target']=='apk') {
      throw const FormatException('تكرار ارتباطات الوحدات المستوردة يتطلب مسار الاستيراد');
    }
    final item=clone(original);
    final newKey=newId(doc);
    item['id']=newKey;
    item.remove('drawerOrder');
    item['drawer']=false;
    final label=original['title'] as String;
    item['title']='${label.length>73?label.substring(0,73):label} — نسخة';
    list.insert(index+1,item);
    final styles=doc['elementAppearance'];
    if(styles is Map&&styles[id] is Map)styles[newKey]=clone(styles[id] as Map);
  }
  static void move(Map doc,String scope,int oldIndex,int newIndex) {
    final list=cards(doc,scope);
    if(oldIndex<0||oldIndex>=list.length||newIndex<0||newIndex>list.length)throw const FormatException('ترتيب غير صالح');
    if(newIndex>oldIndex)newIndex--;
    list.insert(newIndex,list.removeAt(oldIndex));
  }
}

/// Enumerates registered entries, not every source widget. A tool can have
/// display settings, an executable native entry, both, or neither.
class StudioEntry {
  const StudioEntry(this.scope,this.id,this.label,{required this.display,required this.native,required this.enabled});
  final String scope,id,label;
  final bool display,native,enabled;
  String get key=>'$scope/$id';
  static List<StudioEntry> inventory(Map sections) {
    final output=<StudioEntry>[];
    for(final scope in DesignContract.nativeTargets) {
      final settings=Map<String,dynamic>.from(sections[scope] as Map? ?? {});
      final config=FunctionConfig(settings);
      final registered=FunctionConfig.registry[scope]??const <String,String>{};
      final actions={for(final e in NativeActions.targets.entries)if(e.key.startsWith('$scope/'))e.key.split('/').last:e.value};
      for(final id in {...registered.keys,...actions.keys}) {
        final key='$scope/$id';
        final native=NativeActions.targets.containsKey(key);
        output.add(StudioEntry(scope,id,config.label(id,registered[id]??actions[id]!),display:registered.containsKey(id),native:native,
          enabled:native?NativeActions.enabled(key,settings):settings['native']!=false&&config.enabled(id)&&(scope!='library'||settings[id]!=false)));
      }
    }
    return output;
  }
}
