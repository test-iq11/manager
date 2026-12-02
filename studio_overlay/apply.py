"""Apply reviewed Studio additions to the existing manager source, not the ZIP."""
from pathlib import Path
import shutil
import sys
import zlib

project = Path(sys.argv[1]).resolve()
overlay = Path(__file__).resolve().parent
page = project / "lib/advanced_forms_page.dart"
raw = page.read_bytes()
if zlib.crc32(raw) != 0xbb23ad6a:
    raise SystemExit("Unexpected advanced_forms_page.dart baseline; review before patching.")
s = raw.decode("utf-8")

def replace_once(before, after):
    global s
    if s.count(before) != 1:
        raise SystemExit("Missing or ambiguous integration anchor: " + before[:120])
    s = s.replace(before, after, 1)

replace_once("import 'row_workflow.dart';",
             "import 'row_workflow.dart';\nimport 'batch_records.dart';")
replace_once(
    "  Future<void> remove(Map row)async{",
    """  Future<void> batchRecords() async {
    final original = page;
    if (original == null || busy || failed) return;
    final baseline = jsonEncode(original);
    final result = await Navigator.of(context).push<Map<String,dynamic>>(
      MaterialPageRoute(builder: (_) => BatchRecordsPage(page: AdvancedForms.copy(original))));
    if (result == null || !mounted) return;
    final current = page;
    if (current == null || jsonEncode(current) != baseline) {
      notice('تغيرت البيانات أثناء المعاينة. أعد الاختبار قبل الحفظ.');
      return;
    }
    try {
      final next = AdvancedForms.copy(doc);
      final list = AdvancedForms.maps(next['pages']);
      final index = list.indexWhere((p) => p['id'] == current['id']);
      if (index < 0 || result['id'] != current['id']) {
        throw const FormatException('تعذر تحديد الصفحة الأصلية');
      }
      list[index] = result;
      await save(next, backup:true);
    } catch (e) { notice(e); }
  }
  Future<void> remove(Map row)async{""")
replace_once(
    "label:const Text('سجل جديد'))]),for(final link",
    """label:const Text('سجل جديد')),OutlinedButton.icon(
      onPressed:busy||all.isEmpty?null:batchRecords,
      icon:const Icon(Icons.filter_alt_outlined),
      label:const Text('استعلام وتعديل جماعي'))]),for(final link""")

for relative in ("lib/batch_records.dart", "test/batch_records_test.dart"):
    src, dst = overlay / relative, project / relative
    if not src.is_file() or dst.exists():
        raise SystemExit("Missing overlay file or unexpected existing destination: " + relative)

page.write_text(s, encoding="utf-8")
for relative in ("lib/batch_records.dart", "test/batch_records_test.dart"):
    shutil.copyfile(overlay / relative, project / relative)
print("Studio native batch records module integrated; existing source archive preserved.")

# Apply opt-in report improvements only after the original baseline is validated.
import runpy
runpy.run_path(str(overlay / 'print_cells.py'), run_name='__main__')

runpy.run_path(str(overlay / 'phase_one.py'), run_name='__main__')

runpy.run_path(str(overlay / 'native_elements.py'), run_name='__main__')

runpy.run_path(str(overlay / 'native_detail_elements.py'), run_name='__main__')

runpy.run_path(str(overlay / 'phase_one_source.py'), run_name='__main__')

runpy.run_path(str(overlay / 'individual_audit.py'), run_name='__main__')

runpy.run_path(str(overlay / 'studio_remaining.py'), run_name='__main__')
