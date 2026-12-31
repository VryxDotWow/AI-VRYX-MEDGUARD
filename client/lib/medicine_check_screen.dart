import 'package:flutter/material.dart';

const rose = Color(0xFFF36AAB);
const powder = Color(0xFFE5F2F5);
const navy = Color(0xFF142B49);
const teal = Color(0xFF16A995);
const blue = Color(0xFF087E9B);

class MedicineCheckScreen extends StatefulWidget {
  const MedicineCheckScreen({super.key});
  @override
  State<MedicineCheckScreen> createState() => _MedicineCheckScreenState();
}

class _MedicineCheckScreenState extends State<MedicineCheckScreen> {
  final search = TextEditingController();
  final medicines = <String>[];
  String country = 'UAE';
  bool liveSearch = true;
  int tab = 1;

  void addMedicine() {
    final value = search.text.trim();
    if (value.isEmpty) return;
    setState(() {
      if (!medicines.any((m) => m.toLowerCase() == value.toLowerCase())) medicines.add(value);
      search.clear();
    });
  }

  @override
  void dispose() { search.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: rose,
    body: SafeArea(child: LayoutBuilder(builder: (context, box) {
      final wide = box.maxWidth >= 900;
      return Column(children: [
        Expanded(child: SingleChildScrollView(
          padding: EdgeInsets.all(wide ? 24 : 14),
          child: Center(child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1320),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Row(children: [
                const CircleAvatar(radius: 25, backgroundColor: powder,
                  child: Icon(Icons.health_and_safety, color: blue, size: 32)),
                const SizedBox(width: 10),
                const Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('MedGuard AI', style: TextStyle(fontSize: 25, fontWeight: FontWeight.w900, color: Colors.black)),
                  Text('Medicine Intelligence & Safety', style: TextStyle(color: Colors.black, fontSize: 12)),
                ])),
                const Icon(Icons.monitor_heart, color: navy, size: 34),
              ]),
              const SizedBox(height: 20),
              const Row(children: [
                CircleAvatar(radius: 27, backgroundColor: teal,
                  child: Icon(Icons.medication, color: Colors.white, size: 30)),
                SizedBox(width: 12),
                Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('Medicine Side Effect Check', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: Colors.black)),
                  Text('Check individual medicine side effects and interactions with trusted medical sources.',
                    style: TextStyle(color: Colors.black87, fontSize: 13)),
                ])),
              ]),
              const SizedBox(height: 18),
              if (wide) Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(flex: 11, child: medicinePanel()),
                const SizedBox(width: 14),
                Expanded(flex: 8, child: checksPanel()),
              ]) else ...[medicinePanel(), const SizedBox(height: 12), checksPanel()],
              const SizedBox(height: 12),
              if (wide) Row(children: [
                Expanded(child: countryPanel()),
                const SizedBox(width: 12),
                Expanded(child: webPanel()),
              ]) else ...[countryPanel(), const SizedBox(height: 10), webPanel()],
              const SizedBox(height: 18),
              Center(child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560),
                child: SizedBox(width: double.infinity, child: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(colors: [blue, teal]),
                    borderRadius: BorderRadius.circular(30)),
                  child: ElevatedButton.icon(
                    onPressed: () {
                      final message = medicines.isEmpty
                        ? 'Please add at least one medicine.'
                        : 'The interface is ready, but medical-source and AI integrations are not connected yet. No safety analysis was performed.';
                      showDialog(context: context, builder: (_) => AlertDialog(
                        title: const Text('MedGuard AI'),
                        content: Text(message),
                        actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Close'))],
                      ));
                    },
                    icon: const Icon(Icons.search, color: Colors.white),
                    label: const Text('Verify & Check Medicines',
                      style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.transparent, shadowColor: Colors.transparent,
                      padding: const EdgeInsets.symmetric(vertical: 17)),
                  ),
                )),
              )),
              const SizedBox(height: 16),
              panel(child: const Wrap(
                alignment: WrapAlignment.spaceAround, runSpacing: 12, spacing: 14,
                children: [
                  ReportItem(Icons.medical_information, 'Individual side effects'),
                  ReportItem(Icons.link, 'Drug interactions'),
                  ReportItem(Icons.layers, 'Duplicate ingredients'),
                  ReportItem(Icons.verified_user, 'Precautions & next actions'),
                  ReportItem(Icons.description, 'Clickable medical sources'),
                ],
              )),
              const SizedBox(height: 12),
              panel(child: const Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.info_outline, color: blue),
                SizedBox(width: 8),
                Expanded(child: Text(
                  'Important: MedGuard AI provides medicine information and safety support. It is not a diagnosis or prescription. Always consult your doctor or pharmacist.',
                  style: TextStyle(color: Colors.black, fontSize: 11, fontWeight: FontWeight.w600))),
              ])),
            ]),
          )),
        )),
        Container(color: powder, padding: const EdgeInsets.symmetric(vertical: 7),
          child: Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: [
            nav(Icons.home, 'Home', 0),
            nav(Icons.medication_outlined, 'Medicine Check', 1),
            nav(Icons.menu_book, 'Medicine Guide', 2),
            nav(Icons.analytics_outlined, 'Safety Reports', 3),
            nav(Icons.person_outline, 'Profile', 4),
          ])),
      ]);
    })),
  );

  Widget panel({required Widget child}) => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(color: powder, borderRadius: BorderRadius.circular(18),
      border: Border.all(color: Colors.white, width: 1.2),
      boxShadow: const [BoxShadow(color: Color(0x22000000), blurRadius: 7, offset: Offset(0, 3))]),
    child: child,
  );

  Widget titledPanel(String title, IconData icon, Widget child) => panel(child: Column(
    crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Container(padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: navy, borderRadius: BorderRadius.circular(12)),
        child: Row(children: [
          Icon(icon, color: Colors.white),
          const SizedBox(width: 8),
          Text(title, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 16)),
        ])),
      const SizedBox(height: 12),
      child,
    ],
  ));

  Widget medicinePanel() => titledPanel('Add Patient’s Medicines', Icons.looks_one, Column(
    crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      TextField(controller: search, onSubmitted: (_) => addMedicine(),
        decoration: InputDecoration(
          hintText: 'Search medicine (brand or generic name)...',
          hintStyle: const TextStyle(color: Colors.black54, fontSize: 13),
          prefixIcon: const Icon(Icons.search, color: blue),
          suffixIcon: IconButton(onPressed: addMedicine, icon: const Icon(Icons.add_circle, color: teal)),
          filled: true, fillColor: Colors.white,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(13)),
        )),
      const SizedBox(height: 12),
      Text('Selected Medicines (${medicines.length})',
        style: const TextStyle(color: Colors.black, fontWeight: FontWeight.w900)),
      if (medicines.isEmpty) const Padding(
        padding: EdgeInsets.all(12), child: Text('No medicines selected yet.', style: TextStyle(color: Colors.black87))),
      ...medicines.asMap().entries.map((e) => Container(
        margin: const EdgeInsets.only(top: 7), padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0xFF9FC3D6))),
        child: Row(children: [
          const Icon(Icons.medication, color: blue, size: 27),
          const SizedBox(width: 8),
          Expanded(child: Text(e.value, style: const TextStyle(color: Colors.black, fontWeight: FontWeight.w800))),
          IconButton(onPressed: () => setState(() => medicines.removeAt(e.key)),
            icon: const Icon(Icons.close, color: Colors.black)),
        ]))),
      const SizedBox(height: 8),
      OutlinedButton.icon(onPressed: addMedicine, icon: const Icon(Icons.add, color: navy),
        label: const Text('Add another medicine', style: TextStyle(color: navy, fontWeight: FontWeight.w800)),
        style: OutlinedButton.styleFrom(backgroundColor: Colors.white, side: const BorderSide(color: navy))),
    ],
  ));

  Widget checksPanel() => titledPanel('What We Check', Icons.health_and_safety, const Column(children: [
    CheckTile(Icons.monitor_heart, 'Individual Side Effects', 'Common, serious and long-term risks', teal),
    CheckTile(Icons.medication, 'Drug Interactions', 'Effects when medicines are taken together', Color(0xFF7B2CBF)),
    CheckTile(Icons.warning_amber, 'Safety Warnings', 'Important cautions and contraindications', Color(0xFFE87516)),
    CheckTile(Icons.menu_book, 'Trusted Medical References', 'Official and scientific sources', blue),
  ]));

  Widget countryPanel() => titledPanel('Country / Registry', Icons.public,
    DropdownButtonFormField<String>(
      value: country, isExpanded: true, dropdownColor: powder,
      style: const TextStyle(color: Colors.black, fontWeight: FontWeight.w700),
      items: const ['UAE','Saudi Arabia','United States','United Kingdom','Canada','Australia','India','Other / International']
        .map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(),
      onChanged: (v) => setState(() => country = v ?? country),
      decoration: const InputDecoration(filled: true, fillColor: Colors.white, border: OutlineInputBorder()),
    ));

  Widget webPanel() => titledPanel('Live Web Search', Icons.travel_explore,
    SwitchListTile(
      contentPadding: EdgeInsets.zero, value: liveSearch, activeColor: teal,
      title: const Text('Include online medical sources', style: TextStyle(color: Colors.black, fontWeight: FontWeight.w800)),
      subtitle: const Text('Requires a configured search provider', style: TextStyle(color: Colors.black87, fontSize: 11)),
      onChanged: (v) => setState(() => liveSearch = v),
    ));

  Widget nav(IconData icon, String label, int index) => InkWell(
    onTap: () => setState(() => tab = index),
    child: Container(padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
      decoration: BoxDecoration(color: tab == index ? const Color(0xFFF7B7D5) : Colors.transparent,
        borderRadius: BorderRadius.circular(11)),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Icon(icon, color: tab == index ? teal : navy, size: 21),
        Text(label, style: const TextStyle(color: Colors.black, fontSize: 9, fontWeight: FontWeight.w700)),
      ])));

}

class CheckTile extends StatelessWidget {
  final IconData icon; final String title; final String subtitle; final Color color;
  const CheckTile(this.icon, this.title, this.subtitle, this.color, {super.key});
  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.only(bottom: 8), padding: const EdgeInsets.all(10),
    decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(13),
      border: Border.all(color: const Color(0xFFB5D0DD))),
    child: Row(children: [
      CircleAvatar(backgroundColor: color.withOpacity(.13), child: Icon(icon, color: color)),
      const SizedBox(width: 9),
      Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(color: Colors.black, fontWeight: FontWeight.w900, fontSize: 13)),
        Text(subtitle, style: const TextStyle(color: Colors.black87, fontSize: 10)),
      ])),
    ]),
  );
}

class ReportItem extends StatelessWidget {
  final IconData icon; final String label;
  const ReportItem(this.icon, this.label, {super.key});
  @override
  Widget build(BuildContext context) => SizedBox(width: 100, child: Column(children: [
    Icon(icon, color: blue, size: 24),
    Text(label, textAlign: TextAlign.center,
      style: const TextStyle(color: Colors.black, fontSize: 10, fontWeight: FontWeight.w700)),
  ]));
}
