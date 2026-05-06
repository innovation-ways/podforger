#!/usr/bin/env python3
"""Analyze test coverage to identify gaps."""

coverage_data = """
app/__init__.py                                        0      0 100.00%
app/api/__init__.py                                    0      0 100.00%
app/api/v1/__init__.py                                 0      0 100.00%
app/api/v1/admin/__init__.py                           0      0 100.00%
app/api/v1/admin/analytics.py                         51     51   0.00%
app/api/v1/admin/audit_security.py                    48     48   0.00%
app/api/v1/admin/casters.py                          107    107   0.00%
app/api/v1/admin/dashboard.py                         76     76   0.00%
app/api/v1/admin/episodes.py                         160    160   0.00%
app/api/v1/admin/launch_processes.py                  27     27   0.00%
app/api/v1/admin/metrics.py                           30     30   0.00%
app/api/v1/admin/podcasts.py                         184    184   0.00%
app/api/v1/admin/rss_sources.py                       85     85   0.00%
app/api/v1/admin/task_queue.py                        96     96   0.00%
app/api/v1/admin/users.py                             32     32   0.00%
app/api/v1/podcast_wizard.py                          65     65   0.00%
app/api/v1/rss_sources.py                             43     43   0.00%
app/api/v1/user_profile.py                            52     52   0.00%
app/auth/__init__.py                                   2      0 100.00%
app/auth/user_manager.py                              76     76   0.00%
app/core/__init__.py                                   0      0 100.00%
app/core/config.py                                    23      9  60.87%
app/core/database.py                                  26     16  38.46%
app/core/metrics.py                                   74     68   8.11%
app/main.py                                           90     90   0.00%
app/models/__init__.py                                 1      0 100.00%
app/models/associations.py                            16      0 100.00%
app/models/audit.py                                   13      0 100.00%
app/models/audio.py                                   15      0 100.00%
app/models/caster.py                                   9      0 100.00%
app/models/caster_ref.py                              14      0 100.00%
app/models/caster_reference.py                         9      0 100.00%
app/models/classification.py                           9      0 100.00%
app/models/content_area.py                            12      0 100.00%
app/models/episode.py                                 21      0 100.00%
app/models/llm.py                                     10      0 100.00%
app/models/llm_extended.py                            16      0 100.00%
app/models/podcast.py                                 16      0 100.00%
app/models/podforger_config.py                        11      0 100.00%
app/models/rss.py                                     13      0 100.00%
app/models/scheduled_task.py                           7      0 100.00%
app/models/task_queue.py                              10      0 100.00%
app/models/topic.py                                   13      0 100.00%
app/models/tts_job.py                                  8      0 100.00%
app/models/tts_worker.py                               9      0 100.00%
app/models/user.py                                    13      0 100.00%
app/models/user_preference.py                          8      0 100.00%
app/services/__init__.py                               0      0 100.00%
app/services/article_classification_service.py        78     61  21.79%
app/services/caster_reference_service.py              30      9  70.00%
app/services/config_service.py                        39     13  66.67%
app/services/cover_image_service.py                   84     14  83.33%
app/services/episode_scheduling_service.py            78      8  89.74%
app/services/episode_state_service.py                 66     52  21.21%
app/services/prompt_template_service.py               52     40  23.08%
app/services/topic_discovery_service.py              114     90  21.05%
app/services/script_generation_service.py            150    119  20.67%
app/services/llm_config_service.py                   149    130  12.75%
app/services/rss_parser.py                            63     50  20.63%
app/services/rss_source_service.py                    84     68  19.05%
app/services/local_audio_storage_service.py           81     65  19.75%
app/services/podcast_service.py                      158    132  16.46%
app/services/user_podcast_service.py                 150    126  16.00%
app/services/user_profile_service.py                 162    140  13.58%
app/services/public_podcast_service.py                61     50  18.03%
app/services/vibevoice_client.py                     236    215   8.90%
app/services/voice_file_service.py                    56     43  23.21%
app/services/storage_factory.py                       15      8  46.67%
app/services/task_executor.py                        100     13  87.00%
app/services/task_queue_service.py                    81      8  90.12%
app/services/task_scheduler.py                       173     10  94.22%
app/tasks/__init__.py                                  6      0 100.00%
app/tasks/registry.py                                 25      7  72.00%
app/tasks/audio_tasks.py                              92     76  17.39%
app/tasks/classification_tasks.py                     41     30  26.83%
app/tasks/episode_tasks.py                           156    136  12.82%
app/tasks/rss_tasks.py                                40     31  22.50%
app/workers/__init__.py                                3      0 100.00%
app/workers/queue_worker.py                          124    100  19.35%
app/workers/scheduler_daemon.py                       64     45  29.69%
app/workers/tts_worker.py                            181    181   0.00%
TOTAL                                              11824   7276  38.46%
"""

lines = [l.strip() for l in coverage_data.strip().split('\n') if l.strip()]

categories = {
    'api_endpoints': [],
    'models': [],
    'services': [],
    'tasks': [],
    'workers': [],
    'core': [],
    'auth': []
}

for line in lines:
    if line.startswith('app/'):
        parts = line.split()
        if len(parts) >= 4:
            file_path = parts[0]
            try:
                coverage_pct = float(parts[3].replace('%', ''))
            except:
                continue
            
            if '/api/' in file_path:
                categories['api_endpoints'].append((file_path, coverage_pct))
            elif '/models/' in file_path:
                categories['models'].append((file_path, coverage_pct))
            elif '/services/' in file_path:
                categories['services'].append((file_path, coverage_pct))
            elif '/tasks/' in file_path:
                categories['tasks'].append((file_path, coverage_pct))
            elif '/workers/' in file_path:
                categories['workers'].append((file_path, coverage_pct))
            elif '/core/' in file_path:
                categories['core'].append((file_path, coverage_pct))
            elif '/auth/' in file_path:
                categories['auth'].append((file_path, coverage_pct))

print("=" * 80)
print("TEST COVERAGE ANALYSIS")
print("=" * 80)

for cat_name, files in categories.items():
    if not files:
        continue
    
    total_files = len(files)
    zero_cov = len([f for f in files if f[1] == 0])
    high_cov = len([f for f in files if f[1] >= 80])
    avg_cov = sum(f[1] for f in files) / total_files if total_files > 0 else 0
    
    print(f"\n{cat_name.upper().replace('_', ' ')}:")
    print(f"  Total files: {total_files}")
    print(f"  Average coverage: {avg_cov:.1f}%")
    print(f"  Files with 0% coverage: {zero_cov} ({zero_cov*100//total_files if total_files>0 else 0}%)")
    print(f"  Files with 80%+ coverage: {high_cov} ({high_cov*100//total_files if total_files>0 else 0}%)")
    
    if zero_cov > 0:
        print(f"  Zero coverage files:")
        for path, cov in sorted(files, key=lambda x: x[1]):
            if cov == 0:
                print(f"    - {path}")

print("\n" + "=" * 80)
print("MODULES WITH GOOD COVERAGE (>= 80%):")
print("=" * 80)
for cat_name, files in categories.items():
    good = [(p, c) for p, c in files if c >= 80]
    if good:
        for path, cov in sorted(good, key=lambda x: -x[1]):
            print(f"  {cov:5.1f}%  {path}")

print("\n" + "=" * 80)
print("SUMMARY:")
print("=" * 80)
all_files = sum([files for files in categories.values()], [])
total = len(all_files)
zero = len([f for f in all_files if f[1] == 0])
good = len([f for f in all_files if f[1] >= 80])
avg = sum(f[1] for f in all_files) / total if total > 0 else 0

print(f"Total app files: {total}")
print(f"Average coverage: {avg:.1f}%")
print(f"Files with 0% coverage: {zero} ({zero*100//total}%)")
print(f"Files with 80%+ coverage: {good} ({good*100//total}%)")
print(f"Files needing tests: {total - good} ({(total-good)*100//total}%)")
