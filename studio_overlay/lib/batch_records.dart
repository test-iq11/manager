import 'package:flutter/material.dart';
import 'advanced_forms_model.dart';
import 'row_workflow.dart';

/// A typed query condition, interpreted using the existing row workflow.
class BatchCondition {
  const BatchCondition(this.field, this.comparison, this.value);
  final String field, comparison, value;
}

/// Safe local batch edits. The source page is never mutated.
class BatchRecords {
  static Map<String, Map> fields(Map page) => RowWorkflow.fields(page);

  static List<Map<String, dynamic>> matching(Map page, String field, String op, String raw) {
    final fs = fields(page);
    final f = fs[field];
    if (f == null || !RowWorkflow.comparisons.containsKey(op)) {
      throw const FormatException('حقل أو شرط غير مدعوم');
    }
    if (['gt', 'ge', 'lt', 'le'].contains(op) && f['type'] != 'number') {
      throw const FormatException('المقارنة العددية تتطلب رقماً');
    }
    if (!['empty', 'present'].contains(op)) RowWorkflow.literal(f, raw);
    return AdvancedForms.maps(page['rows']).where((r) =>
      RowWorkflow.matches({'field': field, 'op': op, 'value': raw}, r['values'] as Map, fs)
    ).toList();
  }

  /// Validate every clause even if another clause matches no records.
  static List<Map<String, dynamic>> query(Map page, List<BatchCondition> conditions,
      {bool matchAll = true}) {
    if (conditions.isEmpty || conditions.length > 10) {
      throw const FormatException('حدد من شرط واحد إلى عشرة شروط');
    }
    final sets = conditions.map((c) =>
      matching(page, c.field, c.comparison, c.value).map((r) => r['id']).toSet()
    ).toList();
    return AdvancedForms.maps(page['rows']).where((r) {
      final id = r['id'];
      return matchAll ? sets.every((ids) => ids.contains(id))
          : sets.any((ids) => ids.contains(id));
    }).toList();
  }

  static Map<String, dynamic> prepare(
    Map page, {required String filter, required String comparison,
    required String matchValue, required String target, required String action,
    required String value, List<BatchCondition> additional = const [], bool matchAll = true}) {
    final fs = fields(page);
    final f = fs[target];
    if (f == null || !['set', 'add', 'subtract', 'multiply', 'divide'].contains(action)) {
      throw const FormatException('إجراء جماعي غير مدعوم');
    }
    if (action != 'set' && f['type'] != 'number') {
      throw const FormatException('الحساب يتطلب حقلاً رقمياً');
    }
    final operand = RowWorkflow.literal(f, value);
    if (action == 'divide' && operand == 0) throw const FormatException('القسمة على صفر');
    final selected = query(page, [BatchCondition(filter, comparison, matchValue), ...additional],
      matchAll: matchAll);
    if (selected.isEmpty) throw const FormatException('لا توجد سجلات مطابقة');
    final ids = selected.map((r) => r['id']).toSet();
    final next = AdvancedForms.copy(page);
    for (final row in AdvancedForms.maps(next['rows'])) {
      if (!ids.contains(row['id'])) continue;
      final values = Map<String, dynamic>.from(row['values'] as Map);
      try {
        if (action == 'set') {
          values[target] = operand;
        } else {
          final x = values[target];
          if (x is! num || operand is! num || !x.isFinite) {
            throw const FormatException('قيمة حسابية مفقودة أو غير صالحة');
          }
          final result = switch (action) {
            'add' => x + operand,
            'subtract' => x - operand,
            'multiply' => x * operand,
            'divide' => x / operand,
            _ => throw const FormatException('عملية غير مدعومة'),
          };
          if (!result.isFinite) throw const FormatException('نتيجة غير صالحة');
          values[target] = result;
        }
        final applied = RowWorkflow.run(page, values);
        AdvancedForms.validateRow(page, applied.values);
        row['values'] = applied.values;
      } catch (e) {
        throw FormatException('أُلغي التعديل الجماعي بالكامل؛ سجل ' + row['id'].toString() + ': $e');
      }
    }
    AdvancedForms.validatePage(next);
    return next;
  }
}

class BatchRecordsPage extends StatefulWidget {
  const BatchRecordsPage({super.key, required this.page});
  final Map<String, dynamic> page;
  @override
  State<BatchRecordsPage> createState() => _BatchRecordsPageState();
}

class _BatchRecordsPageState extends State<BatchRecordsPage> {
  late final fields = BatchRecords.fields(widget.page);
  String? filter, target;
  String comparison = 'eq', action = 'set', matchValue = '', value = '', error = '';
  Map<String, dynamic>? prepared;
  int count = 0;
  bool matchAll = true;
  final additional = <BatchCondition>[];
  List<Map<String, dynamic>>? queryRows;

  List<BatchCondition> get conditions => [
    BatchCondition(filter!, comparison, matchValue), ...additional,
  ];

  void runQuery() {
    try {
      final rows = BatchRecords.query(widget.page, conditions, matchAll: matchAll);
      setState(() { queryRows = rows; prepared = null; count = rows.length; error = ''; });
    } catch (e) {
      setState(() { queryRows = null; prepared = null; count = 0; error = '$e'; });
    }
  }

  @override
  void initState() {
    super.initState();
    if (fields.isNotEmpty) filter = target = fields.keys.first;
  }

  void change(VoidCallback update) {
    setState(() { update(); prepared = null; queryRows = null; error = ''; count = 0; });
  }

  Widget select(String label, String? selected, Map<String, String> options, ValueChanged<String?> onChanged) =>
    DropdownButtonFormField<String>(
      key: ValueKey('$label-$selected'),
      initialValue: selected,
      isExpanded: true,
      decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
      items: [for (final e in options.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
      onChanged: onChanged,
    );

  void preview() {
    try {
      final matched = BatchRecords.query(widget.page, conditions, matchAll: matchAll);
      final next = BatchRecords.prepare(widget.page, filter: filter!, comparison: comparison,
        matchValue: matchValue, target: target!, action: action, value: value,
        additional: additional, matchAll: matchAll);
      setState(() { prepared = next; queryRows = null; count = matched.length; error = ''; });
    } catch (e) {
      setState(() { prepared = null; queryRows = null; count = 0; error = '$e'; });
    }
  }

  @override
  Widget build(BuildContext context) {
    final labels = {for (final e in fields.entries) e.key: e.value['label'].toString()};
    final comparisons = Map<String, String>.of(RowWorkflow.comparisons)
      ..removeWhere((k, _) => fields[filter]?['type'] != 'number' && ['gt', 'ge', 'lt', 'le'].contains(k));
    final actions = <String, String>{'set': 'تعيين قيمة', if (fields[target]?['type'] == 'number') ...{
      'add': 'إضافة', 'subtract': 'طرح', 'multiply': 'ضرب', 'divide': 'قسمة'}};
    final next = prepared;
    final original = {for (final r in AdvancedForms.maps(widget.page['rows'])) r['id']: r['values'] as Map};
    final changed = next == null ? <Map<String, dynamic>>[] : AdvancedForms.maps(next['rows'])
      .where((r) => (r['values'] as Map).entries.any((e) => original[r['id']]?[e.key] != e.value && labels.containsKey(e.key))).toList();
    return Scaffold(
      appBar: AppBar(title: const Text('الاستعلام والتعديل الجماعي')),
      body: fields.isEmpty ? const Center(child: Text('أضف حقلاً مرئياً قابلاً للتحرير أولاً')) :
      ListView(padding: const EdgeInsets.all(16), children: [
        Text('مساحة العمل: ' + widget.page['title'].toString(), style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: 12),
        const Text('حدد السجلات بشرط، ثم اختبر التعديل. لا يتم حفظ أي سجل قبل اعتماد الدفعة بالكامل، وتُنشأ نسخة محلية مشفرة قبل الحفظ.'),
        const SizedBox(height: 16),
        Card(child: Padding(padding: const EdgeInsets.all(14), child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            const ListTile(leading: Icon(Icons.filter_alt), title: Text('١. الاستعلام عن السجلات')),
            select('حقل الشرط', filter, labels, (v) => change(() { filter = v; comparison = 'eq'; })),
            const SizedBox(height: 10),
            select('المقارنة', comparison, comparisons, (v) => change(() => comparison = v!)),
            if (!['empty', 'present'].contains(comparison)) TextFormField(
              initialValue: matchValue, decoration: const InputDecoration(labelText: 'قيمة الشرط'),
              onChanged: (v) => change(() => matchValue = v)),
            if (additional.isNotEmpty) SwitchListTile(
              title: Text(matchAll ? 'تحقيق جميع الشروط (و)' : 'تحقيق أي شرط (أو)'),
              value: matchAll, onChanged: (v) => change(() => matchAll = v)),
            for (var i = 0; i < additional.length; i++)
              Padding(
                key: ValueKey('condition-$i'),
                padding: const EdgeInsets.only(top: 12),
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Row(children: [
                    Expanded(child: Text('شرط إضافي ${i + 2}')),
                    IconButton(tooltip: 'حذف الشرط', onPressed: () => change(() => additional.removeAt(i)),
                      icon: const Icon(Icons.remove_circle_outline)),
                  ]),
                  select('حقل الشرط الإضافي', additional[i].field, labels, (v) {
                    if (v != null) change(() => additional[i] = BatchCondition(v, 'eq', additional[i].value));
                  }),
                  const SizedBox(height: 8),
                  select('مقارنة إضافية', additional[i].comparison,
                    Map<String, String>.of(RowWorkflow.comparisons)..removeWhere((k, _) =>
                      fields[additional[i].field]?['type'] != 'number' && ['gt', 'ge', 'lt', 'le'].contains(k)),
                    (v) { if (v != null) change(() => additional[i] = BatchCondition(additional[i].field, v, additional[i].value)); }),
                  if (!['empty', 'present'].contains(additional[i].comparison))
                    TextFormField(
                      key: ValueKey('condition-value-$i-${additional[i].field}-${additional[i].comparison}-${additional.length}'),
                      initialValue: additional[i].value,
                      decoration: const InputDecoration(labelText: 'قيمة الشرط الإضافي'),
                      onChanged: (v) => change(() => additional[i] = BatchCondition(additional[i].field, additional[i].comparison, v))),
                ]),
              ),
            const SizedBox(height: 10),
            OutlinedButton.icon(onPressed: additional.length >= 9 ? null : () =>
              change(() => additional.add(BatchCondition(fields.keys.first, 'eq', ''))),
              icon: const Icon(Icons.add), label: const Text('إضافة شرط')),
            FilledButton.tonalIcon(onPressed: runQuery, icon: const Icon(Icons.search),
              label: const Text('عرض النتائج دون تعديل')),
          ],
        ))),
        Card(child: Padding(padding: const EdgeInsets.all(14), child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            const ListTile(leading: Icon(Icons.calculate), title: Text('٢. الإجراء الجماعي')),
            select('الحقل المراد تعديله', target, labels, (v) => change(() { target = v; action = 'set'; })),
            const SizedBox(height: 10),
            select('العملية', action, actions, (v) => change(() => action = v!)),
            TextFormField(initialValue: value, decoration: const InputDecoration(labelText: 'القيمة أو المعامل'),
              onChanged: (v) => change(() => value = v)),
          ],
        ))),
        FilledButton.icon(onPressed: preview, icon: const Icon(Icons.play_circle), label: const Text('اختبار الدفعة دون حفظ')),
        if (error.isNotEmpty) Text(error, style: TextStyle(color: Theme.of(context).colorScheme.error)),
        if (queryRows != null) ...[
          Text('نتائج الاستعلام: ${queryRows!.length} سجل'),
          if (queryRows!.isEmpty) const Text('لا توجد سجلات مطابقة'),
          for (final row in queryRows!.take(20))
            Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(
              crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('سجل ' + row['id'].toString()),
                for (final entry in labels.entries)
                  Text(entry.value + ': ' + AdvancedForms.display((row['values'] as Map)[entry.key])),
              ],
            ))),
          if (queryRows!.length > 20) const Text('تُعرض أول عشرين نتيجة فقط؛ العدد الإجمالي يشمل جميع النتائج.'),
        ],
        if (next != null) ...[
          Text('$count سجل مطابق • ' + changed.length.toString() + ' سجل تغيرت قيمه'),
          for (final row in changed.take(10)) Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(
            crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('سجل ' + row['id'].toString()),
              for (final e in (row['values'] as Map).entries.where((e) => labels.containsKey(e.key) && original[row['id']]?[e.key] != e.value))
                Text((labels[e.key] ?? e.key.toString()) + ': ' + AdvancedForms.display(original[row['id']]?[e.key]) + ' ← ' + AdvancedForms.display(e.value)),
            ],
          ))),
          if (changed.length > 10) const Text('تعرض المعاينة أول عشرة سجلات متغيرة.'),
          FilledButton.icon(
            onPressed: changed.isEmpty ? null : () async {
              final ok = await showDialog<bool>(context: context, builder: (c) => AlertDialog(
                title: const Text('اعتماد التعديل الجماعي؟'),
                content: Text('سيتم تعديل ' + changed.length.toString() + ' سجل محلي بعد إنشاء نسخة مشفرة.'),
                actions: [TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('إلغاء')),
                  FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('اعتماد'))],
              ));
              if (ok == true && mounted) Navigator.pop(context, next);
            },
            icon: const Icon(Icons.save), label: const Text('اعتماد التعديل الجماعي'),
          ),
        ],
      ]),
    );
  }
}
