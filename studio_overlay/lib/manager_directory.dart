import 'package:flutter/material.dart';

import 'design_contract.dart';
import 'function_config.dart';
import 'native_actions.dart';
import 'native_preview/native_site_catalog.dart';
import 'preview_design_tokens.dart';

enum ManagerKind {
  section('الأقسام', Icons.folder_open_rounded),
  tool('الأدوات', Icons.tune_rounded),
  element('العناصر', Icons.widgets_outlined),
  card('البطاقات', Icons.dashboard_customize_outlined);

  const ManagerKind(this.label, this.icon);
  final String label;
  final IconData icon;
}

const managerSections = {
  'schedule': (
    Icons.calendar_month_outlined,
    'الحصص والتوزيع',
    Color(0xff3c609f),
  ),
  'records': (Icons.co_present_outlined, 'السجلات والحضور', Color(0xff366f61)),
  'library': (
    Icons.local_library_outlined,
    'الكتب والمراحل',
    Color(0xff876534),
  ),
  'schoolTools': (
    Icons.work_outline,
    'المهام ومتابعة المدرسة',
    Color(0xff795b92),
  ),
  'lists': (Icons.fact_check_outlined, 'القوائم والكشوف', Color(0xff46657b)),
  'questions': (Icons.quiz_outlined, 'الأسئلة والأوراق', Color(0xff934b68)),
  'khattati': (
    Icons.edit_calendar_outlined,
    'خطط الدروس والإنجاز',
    Color(0xff39757d),
  ),
  'notifications': (
    Icons.notifications_active_outlined,
    'الحصص والتنبيهات',
    Color(0xff965c43),
  ),
};

String _normalize(String value) => value
    .toLowerCase()
    .replaceAll(RegExp('[ًٌٍَُِّْـ]'), '')
    .replaceAll(RegExp('[أإآٱ]'), 'ا')
    .replaceAll('ى', 'ي');

class ManagerEntry {
  ManagerEntry(this.kind, this.scope, this.id, this.label, [this.detail = '']);
  final ManagerKind kind;
  final String scope, id, label, detail;
  String get section => targetLabels[scope] ?? 'الرئيسية';
  late final terms = _normalize('$label $detail $section $id $scope');
}

List<ManagerEntry> managerDirectory(Map draft) {
  final result = <ManagerEntry>[];
  final sections = draft['sections'] as Map? ?? {};
  final styles = draft['elementAppearance'] as Map? ?? {};
  for (final scope in DesignContract.nativeTargets) {
    result.add(
      ManagerEntry(ManagerKind.section, scope, scope, targetLabels[scope]!),
    );
    final settings = Map<String, dynamic>.from(sections[scope] as Map? ?? {});
    final config = FunctionConfig(settings);
    final tools = FunctionConfig.registry[scope]!;
    for (final entry in tools.entries) {
      result.add(
        ManagerEntry(
          ManagerKind.tool,
          scope,
          entry.key,
          config.label(entry.key, entry.value),
          entry.value,
        ),
      );
    }
    for (final entry in NativeActions.targets.entries.where(
      (e) => e.key.startsWith('$scope/'),
    )) {
      final id = NativeActions.parse(entry.key).$2;
      if (!tools.containsKey(id)) {
        result.add(ManagerEntry(ManagerKind.tool, scope, id, entry.value));
      }
    }
  }
  for (final site in nativeSiteCatalog.entries) {
    final parts = site.value.split(' · ');
    final label = (styles[site.key] as Map?)?['labelText'] as String?;
    result.add(
      ManagerEntry(
        ManagerKind.element,
        site.key.split('/')[1],
        site.key,
        label ?? parts.first,
        label == null ? parts.skip(1).join(' · ') : site.value,
      ),
    );
  }
  for (final scope in ['home', ...DesignContract.nativeTargets]) {
    final owner = scope == 'home' ? draft : sections[scope] as Map?;
    for (final card in (owner?['cards'] as List? ?? []).whereType<Map>()) {
      result.add(
        ManagerEntry(
          ManagerKind.card,
          scope,
          card['id'] as String,
          card['title'] as String,
          card['description'] as String? ?? '',
        ),
      );
    }
  }
  return result;
}

class ManagerDirectory extends StatefulWidget {
  const ManagerDirectory({super.key, required this.entries});
  final List<ManagerEntry> entries;
  @override
  State<ManagerDirectory> createState() => _ManagerDirectoryState();
}

class _ManagerDirectoryState extends State<ManagerDirectory> {
  String query = '';
  String? scope;
  ManagerKind? kind;
  final search = TextEditingController();
  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final words = _normalize(query)
        .split(RegExp(r'\s+'))
        .where((s) => s.isNotEmpty)
        .toList();
    final results = widget.entries
        .where(
          (e) =>
              (scope == null || e.scope == scope) &&
              (kind == null || e.kind == kind) &&
              words.every(e.terms.contains),
        )
        .toList();
    return Scaffold(
      appBar: AppBar(title: const Text('دليل الإدارة')),
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
              child: TextField(
                controller: search,
                onChanged: (v) => setState(() => query = v),
                decoration: InputDecoration(
                  prefixIcon: const Icon(Icons.search),
                  hintText: 'ابحث باسم القسم أو الأداة أو العنصر',
                  suffixIcon: query.isEmpty
                      ? null
                      : IconButton(
                          tooltip: 'مسح البحث',
                          icon: const Icon(Icons.close),
                          onPressed: () {
                            search.clear();
                            setState(() => query = '');
                          },
                        ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: DropdownButton<String>(
                isExpanded: true,
                value: scope ?? '',
                items: [
                  const DropdownMenuItem(
                    value: '',
                    child: Text('جميع الأقسام'),
                  ),
                  const DropdownMenuItem(
                    value: 'home',
                    child: Text('الرئيسية'),
                  ),
                  for (final s in managerSections.keys)
                    DropdownMenuItem(value: s, child: Text(targetLabels[s]!)),
                ],
                onChanged: (v) => setState(() => scope = v == '' ? null : v),
              ),
            ),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              child: Row(
                children: [
                  for (final value in <ManagerKind?>[
                    null,
                    ...ManagerKind.values,
                  ])
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 3),
                      child: ChoiceChip(
                        label: Text(value?.label ?? 'الكل'),
                        selected: value == kind,
                        onSelected: (_) => setState(() => kind = value),
                      ),
                    ),
                ],
              ),
            ),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Text(
                  '${results.length} نتيجة',
                  style: Theme.of(context).textTheme.labelMedium,
                ),
              ),
            ),
            Expanded(
              child: results.isEmpty
                  ? const Center(child: Text('لم يُعثر على نتائج مطابقة'))
                  : ListView.builder(
                      key: ValueKey((kind, scope, query)),
                      itemCount: results.length,
                      itemBuilder: (context, index) {
                        final e = results[index];
                        return ListTile(
                          key: ValueKey((e.kind, e.scope, e.id)),
                          leading: Icon(e.kind.icon),
                          title: Text(e.label),
                          trailing: const Icon(Icons.chevron_left),
                          subtitle: Text(
                            [
                              e.section,
                              e.kind.label,
                              if (e.detail.isNotEmpty && e.detail != e.label)
                                e.detail,
                            ].join(' · '),
                          ),
                          onTap: () => Navigator.pop(context, e),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class ManagerOverview extends StatelessWidget {
  const ManagerOverview({
    super.key,
    required this.search,
    required this.openSection,
  });
  final VoidCallback search;
  final ValueChanged<String> openSection;
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Container(
          padding: const EdgeInsets.all(22),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(22),
            gradient: const LinearGradient(
              begin: AlignmentDirectional.topStart,
              end: AlignmentDirectional.bottomEnd,
              colors: [Color(0xff293653), Color(0xff374866)],
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.account_tree_outlined, color: Color(0xffcbdbfa)),
              const SizedBox(height: 14),
              Text(
                'خريطة التطبيق',
                style: theme.textTheme.headlineSmall?.copyWith(
                  color: Colors.white,
                  fontWeight: FontWeight.w800,
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'اختر قسماً لتحريره، أو ابحث عن بطاقة أو أداة داخل شاشاته.',
                style: TextStyle(color: Color(0xffe0e8fa)),
              ),
              const SizedBox(height: 16),
              FilledButton.tonalIcon(
                onPressed: search,
                icon: const Icon(Icons.search),
                label: const Text('بحث في التطبيق'),
              ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsetsDirectional.fromSTEB(4, 20, 4, 8),
          child: Text('أقسام التطبيق', style: theme.textTheme.titleLarge),
        ),
        LayoutBuilder(
          builder: (context, constraints) {
            final columns = constraints.maxWidth >= 750
                ? 3
                : constraints.maxWidth >= 520
                ? 2
                : 1;
            final width = (constraints.maxWidth - (columns - 1) * 10) / columns;
            return Wrap(
              spacing: 10,
              runSpacing: 8,
              children: [
                for (final s in managerSections.entries)
                  SizedBox(
                    width: width,
                    child: Card(
                      margin: EdgeInsets.zero,
                      child: ListTile(
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 12,
                          vertical: 4,
                        ),
                        leading: DecoratedBox(
                          decoration: BoxDecoration(
                            color: s.value.$3,
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Padding(
                            padding: const EdgeInsets.all(10),
                            child: Icon(
                              s.value.$1,
                              color: Colors.white,
                              size: 21,
                            ),
                          ),
                        ),
                        title: Text(targetLabels[s.key]!),
                        subtitle: Text(s.value.$2),
                        trailing: const Icon(Icons.chevron_left),
                        onTap: () => openSection(s.key),
                      ),
                    ),
                  ),
              ],
            );
          },
        ),
      ],
    );
  }
}
