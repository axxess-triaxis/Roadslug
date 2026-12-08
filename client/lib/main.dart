import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';

const _apiUrl = String.fromEnvironment(
  'ROADSLUG_API_URL',
  defaultValue: 'http://127.0.0.1:8000',
);

void main() {
  runApp(const RoadslugApp());
}

class RoadslugApp extends StatelessWidget {
  const RoadslugApp({super.key});

  @override
  Widget build(BuildContext context) {
    const ink = Color(0xFF142820);
    const green = Color(0xFF14785A);
    return MaterialApp(
      title: 'Roadslug',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: green,
          primary: green,
          surface: const Color(0xFFF7F8F5),
        ),
        scaffoldBackgroundColor: const Color(0xFFF7F8F5),
        appBarTheme: const AppBarTheme(
          backgroundColor: Color(0xFFF7F8F5),
          foregroundColor: ink,
          elevation: 0,
        ),
        useMaterial3: true,
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: Colors.white,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: Color(0xFFDCE3DD)),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: Color(0xFFDCE3DD)),
          ),
        ),
      ),
      home: const AnalysisPage(),
    );
  }
}

class AnalysisPage extends StatefulWidget {
  const AnalysisPage({super.key});

  @override
  State<AnalysisPage> createState() => _AnalysisPageState();
}

class _AnalysisPageState extends State<AnalysisPage> {
  final _formKey = GlobalKey<FormState>();
  final _usernameController = TextEditingController();
  final _roleController = TextEditingController();
  Map<String, dynamic>? _result;
  String? _error;
  bool _loading = false;

  @override
  void dispose() {
    _usernameController.dispose();
    _roleController.dispose();
    super.dispose();
  }

  Future<void> _analyze() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
      _result = null;
    });

    try {
      final response = await http
          .post(
            Uri.parse('$_apiUrl/api/analyze/'),
            headers: const {'Content-Type': 'application/json'},
            body: jsonEncode({
              'github_username': _usernameController.text.trim(),
              'role_description': _roleController.text.trim(),
            }),
          )
          .timeout(const Duration(seconds: 90));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map) {
        throw const FormatException('Unexpected response from Roadslug.');
      }
      final body = Map<String, dynamic>.from(decoded);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw Exception(body['error'] ?? 'Analysis could not be completed.');
      }
      if (!mounted) return;
      setState(() => _result = body);
    } on http.ClientException {
      if (mounted) {
        setState(() => _error = 'Could not connect to Roadslug. Check that the API is running.');
      }
    } on FormatException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } on Exception catch (error) {
      if (mounted) {
        setState(() => _error = error.toString().replaceFirst('Exception: ', ''));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'roadslug',
          style: TextStyle(fontWeight: FontWeight.w800, letterSpacing: -1),
        ),
        actions: [
          TextButton.icon(
            onPressed: () => showAboutDialog(
              context: context,
              applicationName: 'Roadslug',
              applicationVersion: '0.1.0',
              children: const [
                Text(
                  'Roadslug finds text signals in a small sample of public repositories. '
                  'It does not score a person or determine their ability.',
                ),
              ],
            ),
            icon: const Icon(Icons.info_outline, size: 18),
            label: const Text('About'),
          ),
          const SizedBox(width: 12),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: ListView(
            padding: const EdgeInsets.fromLTRB(20, 24, 20, 56),
            children: [
              Text(
                'Turn role requirements into proof of work.',
                style: theme.textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.w800,
                  letterSpacing: -1,
                  height: 1.1,
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'Compare a role you provide with public GitHub project descriptions and READMEs. '
                'Every result includes its source and limits.',
                style: theme.textTheme.bodyLarge?.copyWith(color: Colors.black54),
              ),
              const SizedBox(height: 28),
              _buildForm(theme),
              if (_loading) ...[
                const SizedBox(height: 24),
                const LinearProgressIndicator(),
                const SizedBox(height: 10),
                const Text('Reading public repositories. This may take a moment.'),
              ],
              if (_error case final error?) ...[
                const SizedBox(height: 20),
                _MessageCard(
                  icon: Icons.error_outline,
                  color: const Color(0xFF9C352D),
                  message: error,
                ),
              ],
              if (_result case final result?) ...[
                const SizedBox(height: 32),
                _buildResults(theme, result),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildForm(ThemeData theme) {
    return Card(
      color: Colors.white,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: const BorderSide(color: Color(0xFFE2E7E1)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TextFormField(
                controller: _usernameController,
                decoration: const InputDecoration(
                  labelText: 'Public GitHub username',
                  hintText: 'octocat',
                  prefixIcon: Icon(Icons.alternate_email),
                ),
                textInputAction: TextInputAction.next,
                validator: (value) {
                  final username = value?.trim() ?? '';
                  if (username.isEmpty) return 'Enter a GitHub username.';
                  if (!RegExp(r'^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$')
                      .hasMatch(username)) {
                    return 'Enter a valid GitHub username.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 14),
              TextFormField(
                controller: _roleController,
                minLines: 5,
                maxLines: 9,
                maxLength: 6000,
                decoration: const InputDecoration(
                  labelText: 'Role description',
                  hintText: 'Paste the skills and responsibilities you want to compare against...',
                  alignLabelWithHint: true,
                ),
                validator: (value) {
                  final length = value?.trim().length ?? 0;
                  if (length < 30) return 'Add at least 30 characters.';
                  return null;
                },
              ),
              const SizedBox(height: 4),
              FilledButton.icon(
                onPressed: _loading ? null : _analyze,
                icon: const Icon(Icons.search),
                label: const Text('Find evidence and gaps'),
                style: FilledButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'Only public repositories are checked. The API stores role descriptions and results; '
                'do not paste confidential text.',
                style: theme.textTheme.bodySmall?.copyWith(color: Colors.black54),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildResults(ThemeData theme, Map<String, dynamic> result) {
    final profile = Map<String, dynamic>.from(result['profile'] as Map);
    final assessments = (result['assessments'] as List)
        .map((item) => Map<String, dynamic>.from(item as Map))
        .toList();
    final limitations = (result['limitations'] as List).cast<String>();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Your evidence snapshot', style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800)),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            _Tag(text: '@${profile['username']}'),
            _Tag(text: '${profile['repositories_reviewed']} repositories reviewed'),
            _Tag(text: '${result['evidence_found']} of ${result['role_skills_assessed']} with text signals'),
          ],
        ),
        const SizedBox(height: 8),
        Text(
          'Language metadata: ${(profile['languages_seen'] as List).join(', ')}. '
          'Shown for context only; it is not counted as evidence.',
          style: theme.textTheme.bodySmall?.copyWith(color: Colors.black54),
        ),
        const SizedBox(height: 18),
        if (assessments.isEmpty)
          const _MessageCard(
            icon: Icons.info_outline,
            color: Color(0xFF765A16),
            message: 'No supported role skills matched the current skill catalog. '
                'That is a catalog limitation, not a judgment about the role.',
          ),
        for (final assessment in assessments) _AssessmentCard(data: assessment),
        const SizedBox(height: 12),
        ExpansionTile(
          tilePadding: EdgeInsets.zero,
          title: const Text('How to read this analysis'),
          children: [
            for (final limitation in limitations)
              ListTile(
                dense: true,
                leading: const Icon(Icons.remove, size: 18),
                title: Text(limitation),
              ),
          ],
        ),
      ],
    );
  }
}

class _AssessmentCard extends StatelessWidget {
  const _AssessmentCard({required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final found = data['status'] == 'evidence_found';
    final evidence = (data['evidence'] as List)
        .map((item) => Map<String, dynamic>.from(item as Map))
        .toList();
    final challenge = data['challenge'];
    final color = found ? const Color(0xFF14785A) : const Color(0xFF765A16);
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      color: Colors.white,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: Color(0xFFE2E7E1)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    data['skill'] as String,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
                  ),
                ),
                _Tag(
                  text: found ? 'Text signal found' : 'No public evidence found',
                  color: color,
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              'Confidence: ${data['confidence']} — a text match is not proof of proficiency.',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Colors.black54),
            ),
            for (final item in evidence) ...[
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFF5F7F4),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${item['repository']} · ${item['source']}',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 4),
                    Text(item['excerpt'] as String),
                    Align(
                      alignment: Alignment.centerRight,
                      child: TextButton(
                        onPressed: () => _openRepository(context, item['url'] as String),
                        child: const Text('Open repository'),
                      ),
                    ),
                  ],
                ),
              ),
            ],
            if (challenge is Map) ...[
              const Divider(height: 24),
              Text('Build-to-proof idea: ${challenge['title']}',
                  style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 4),
              Text(challenge['outcome'] as String),
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _openRepository(BuildContext context, String url) async {
    final opened = await launchUrl(
      Uri.parse(url),
      mode: LaunchMode.externalApplication,
    );
    if (!opened && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Could not open this repository link.')),
      );
    }
  }
}

class _Tag extends StatelessWidget {
  const _Tag({required this.text, this.color});

  final String text;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final foreground = color ?? const Color(0xFF39493E);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: foreground.withAlpha(20),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        text,
        style: TextStyle(color: foreground, fontSize: 12, fontWeight: FontWeight.w700),
      ),
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard({
    required this.icon,
    required this.color,
    required this.message,
  });

  final IconData icon;
  final Color color;
  final String message;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: Colors.white,
      elevation: 0,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: color),
            const SizedBox(width: 10),
            Expanded(child: Text(message)),
          ],
        ),
      ),
    );
  }
}
