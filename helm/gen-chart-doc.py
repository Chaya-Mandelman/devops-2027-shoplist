import html, sys, os

chart = sys.argv[1]
out = sys.argv[2]

def src(rel):
    with open(os.path.join(chart, rel), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n").rstrip()

# (file, kind, k8s name, purpose, settings[(key, value, note)], links)
FILES = [
  ("Chart.yaml", "מטא-דאטה", "shoplist", "תעודת הזהות של ה-chart: שם, גרסה ותיאור.",
   [("name", "shoplist", "שם ה-chart"), ("version", "0.1.0", "גרסת ה-chart"), ("appVersion", "1.0.0", "גרסת האפליקציה")], []),
  ("values.yaml", "ערכי ברירת מחדל", "-", "כל ההגדרות שאפשר לשנות. התבניות קוראות מכאן דרך .Values. השם חייב להיות values.yaml בדיוק.",
   [], []),
  ("values-test.yaml", "דריסת ערכים", "-", "קובץ שדורס חלק מ-values.yaml. נטען עם -f.",
   [("frontend.nodePort", "30081", "במקום 30080"), ("backend.replicas", "3", "במקום 1")], []),
  ("templates/postgres-secret.yml", "Secret", "postgres-secret", "שם המסד, המשתמש והסיסמה. Helm מקודד אותם ל-base64 עם b64enc.",
   [("type", "Opaque", ""), ("POSTGRES_DB", ".Values.postgres.database | b64enc", ""), ("POSTGRES_USER", ".Values.postgres.user | b64enc", ""), ("POSTGRES_PASSWORD", ".Values.postgres.password | b64enc", "")],
   ["postgres", "backend", "backup"]),
  ("templates/postgres-configmap-init.yml", "ConfigMap", "postgres-init", "init.sql שיוצר את טבלת products בהפעלה הראשונה.",
   [("init.sql", "CREATE TABLE products", "id, name, price, quantity, category, bought")], ["postgres"]),
  ("templates/postgres-pvc.yml", "PersistentVolumeClaim", "postgres-pvc", "הארונית של postgres. המוצרים נשמרים גם כשה-pod נמחק.",
   [("accessModes", "ReadWriteOnce", "node אחד כותב"), ("storage", ".Values.postgres.storage", "1Gi"), ("resource-policy", "keep", "לא נמחק ב-helm uninstall")], ["postgres"]),
  ("templates/postgres-deployment.yml", "Deployment", "postgres", "pod אחד של postgres:15-alpine.",
   [("replicas", "1", "קבוע"), ("image", "postgres:15-alpine", ""), ("port", "5432", ""), ("envFrom", "postgres-secret", ""),
    ("readinessProbe", "pg_isready", "exec, כל 10 שניות"), ("volume /var/lib/postgresql/data", "postgres-pvc", ""), ("volume /docker-entrypoint-initdb.d", "postgres-init", ""),
    ("resources", "100m / 256Mi → 1 / 512Mi", "requests → limits")], []),
  ("templates/postgres-service.yml", "Service", "postgres", "כתובת קבועה ל-postgres. השם הוא הכתובת.",
   [("type", "ClusterIP", "ברירת מחדל"), ("port", "5432 → 5432", ""), ("selector", "app: postgres", "")], ["backend", "backup"]),
  ("templates/backend-deployment.yml", "Deployment", "backend", "שרת Flask. מתחבר ל-postgres עם פרטים מה-Secret.",
   [("replicas", ".Values.backend.replicas", "1 (3 ב-test)"), ("image", "shoplist-backend:local", ""), ("port", "5000", ""),
    ("DB_HOST", "postgres", "שם ה-Service"), ("DB_NAME / DB_USER / DB_PASSWORD", "postgres-secret", "secretKeyRef"),
    ("readinessProbe", "GET /health :5000", "כל 10 שניות"), ("resources", "100m / 128Mi → 500m / 256Mi", "requests → limits")], []),
  ("templates/backend-service.yml", "Service", "backend", "כתובת קבועה ל-backend.",
   [("type", "ClusterIP", ""), ("port", "5000 → 5000", ""), ("selector", "app: backend", "")], ["stats", "frontend"]),
  ("templates/backend-hpa.yml", "HorizontalPodAutoscaler", "backend", "מגדיל ומקטין את backend לפי CPU. נוצר רק אם autoscaling.enabled הוא true.",
   [("enabled", "false", "אין metrics-server ב-Docker Desktop"), ("minReplicas", "1", ""), ("maxReplicas", "5", ""), ("averageUtilization", "70", "אחוז מ-requests.cpu")], ["backend"]),
  ("templates/stats-deployment.yml", "Deployment", "stats", "שירות הסטטיסטיקה. מדבר רק עם backend.",
   [("replicas", ".Values.stats.replicas", "1"), ("image", "shoplist-stats:local", ""), ("port", "3000", ""),
    ("BACKEND_URL", "http://backend:5000", ""), ("readinessProbe", "GET /health :3000", ""), ("resources", "50m / 64Mi → 250m / 128Mi", "requests → limits")], []),
  ("templates/stats-service.yml", "Service", "stats", "כתובת קבועה ל-stats.",
   [("type", "ClusterIP", ""), ("port", "3000 → 3000", ""), ("selector", "app: stats", "")], ["frontend"]),
  ("templates/frontend-deployment.yml", "Deployment", "frontend", "nginx שמגיש את האתר ומעביר בקשות ל-backend ול-stats.",
   [("replicas", ".Values.frontend.replicas", "1"), ("image", "shoplist-frontend:local", ""), ("port", "80", ""), ("resources", "50m / 32Mi → 200m / 64Mi", "requests → limits")], []),
  ("templates/frontend-service.yml", "Service", "frontend", "הדלת מהמחשב לאתר.",
   [("type", "NodePort", ""), ("port", "80 → 80", ""), ("nodePort", ".Values.frontend.nodePort", "30080 (30081 ב-test)")], []),
  ("templates/backup-pvc.yml", "PersistentVolumeClaim", "backup-pvc", "ארונית נפרדת לגיבויים. נוצרת רק אם backup.enabled הוא true.",
   [("accessModes", "ReadWriteOnce", ""), ("storage", ".Values.backup.storage", "1Gi"), ("resource-policy", "keep", "")], ["backup"]),
  ("templates/backup-cronjob.yml", "CronJob", "backup", "גיבוי לילי: pg_dump לקובץ ב-backup-pvc. נוצר רק אם backup.enabled הוא true.",
   [("schedule", "0 2 * * *", "כל לילה ב-02:00, לפי שעון ה-cluster (בדרך כלל UTC)"), ("successfulJobsHistoryLimit", "3", ""), ("backoffLimit", "2", ""),
    ("restartPolicy", "OnFailure", ""), ("image", "postgres:15-alpine", ""), ("envFrom", "postgres-secret", ""), ("volume /backup", "backup-pvc", ""),
    ("resources", "50m / 64Mi → 500m / 256Mi", "requests → limits")], []),
]

KIND_CLASS = {"Deployment": "k-dep", "Service": "k-svc", "Secret": "k-sec", "ConfigMap": "k-cm", "PersistentVolumeClaim": "k-pvc",
              "CronJob": "k-cron", "HorizontalPodAutoscaler": "k-hpa"}

VALUES = [
  ("imagePullPolicy", "Never", "התמונות נבנו מקומית, לא מושכים מ-registry"),
  ("backend.replicas", "1", ""), ("backend.image", "shoplist-backend:local", ""),
  ("backend.resources", "100m/128Mi → 500m/256Mi", ""),
  ("backend.autoscaling", "enabled: false, 1–5, 70%", ""),
  ("stats.replicas", "1", ""), ("stats.image", "shoplist-stats:local", ""), ("stats.resources", "50m/64Mi → 250m/128Mi", ""),
  ("frontend.replicas", "1", ""), ("frontend.nodePort", "30080", ""), ("frontend.image", "shoplist-frontend:local", ""), ("frontend.resources", "50m/32Mi → 200m/64Mi", ""),
  ("postgres.database", "shoplist", ""), ("postgres.user", "shopuser", ""), ("postgres.password", "shoppass", "לסביבת לימוד בלבד"),
  ("postgres.storage", "1Gi", ""), ("postgres.resources", "100m/256Mi → 1/512Mi", ""),
  ("backup.enabled", "true", ""), ("backup.schedule", "0 2 * * *", ""), ("backup.storage", "1Gi", ""), ("backup.resources", "50m/64Mi → 500m/256Mi", ""),
]

e = html.escape

def slug(p): return "f-" + p.replace("/", "-").replace(".", "-")

toc = "".join(f'<a href="#{slug(f)}"><span class="kind {KIND_CLASS.get(k, "k-meta")}">{e(k)}</span><code>{e(f.split("/")[-1])}</code></a>' for f, k, *_ in FILES)

cards = []
for f, kind, name, purpose, settings, used_by in FILES:
    rows = "".join(f"<tr><td><code>{e(a)}</code></td><td><code>{e(b)}</code></td><td>{e(c)}</td></tr>" for a, b, c in settings)
    table = f'<table><thead><tr><th>הגדרה</th><th>ערך</th><th>הערה</th></tr></thead><tbody>{rows}</tbody></table>' if rows else ""
    used = f'<p class="used">משמש את: {" ".join(f"<code>{e(u)}</code>" for u in used_by)}</p>' if used_by else ""
    cards.append(f'''<section class="card" id="{slug(f)}">
  <header><span class="kind {KIND_CLASS.get(kind, "k-meta")}">{e(kind)}</span><h3><code>{e(f)}</code></h3>{f'<span class="k8sname">name: <code>{e(name)}</code></span>' if name != "-" else ""}</header>
  <p>{e(purpose)}</p>{used}
  {table}
  <details><summary>תוכן הקובץ</summary><pre dir="ltr"><code>{e(src(f))}</code></pre></details>
</section>''')

vrows = "".join(f"<tr><td><code>{e(a)}</code></td><td><code>{e(b)}</code></td><td>{e(c)}</td></tr>" for a, b, c in VALUES)

page = f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ShopList Helm Chart</title>
<style>
:root {{
  --bg:#f7f7f5; --surface:#ffffff; --text:#1d1d1f; --muted:#6b6b70; --border:#e3e3e0; --code-bg:#f1f1ee; --accent:#2f5bd3;
  --dep:#2f5bd3; --svc:#1f8a5b; --sec:#b4442f; --cm:#8a5a00; --pvc:#7a3fb8; --cron:#b8327a; --hpa:#0e7f8c; --meta:#5b5b60;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg:#141416; --surface:#1d1d20; --text:#ececee; --muted:#9a9aa2; --border:#2e2e33; --code-bg:#26262a; --accent:#7f9cff;
  --dep:#7f9cff; --svc:#5fcf9c; --sec:#f08a74; --cm:#e0b45a; --pvc:#bd94f0; --cron:#f07ab8; --hpa:#5fc9d6; --meta:#a0a0a8;
}} }}
:root[data-theme="dark"] {{
  --bg:#141416; --surface:#1d1d20; --text:#ececee; --muted:#9a9aa2; --border:#2e2e33; --code-bg:#26262a; --accent:#7f9cff;
  --dep:#7f9cff; --svc:#5fcf9c; --sec:#f08a74; --cm:#e0b45a; --pvc:#bd94f0; --cron:#f07ab8; --hpa:#5fc9d6; --meta:#a0a0a8;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--text); font:15px/1.6 system-ui,"Segoe UI",Arial,sans-serif; }}
main {{ max-width:1000px; margin:0 auto; padding:32px 16px 64px; }}
h1 {{ font-size:28px; margin:0 0 4px; }} h2 {{ font-size:20px; margin:40px 0 12px; }} h3 {{ font-size:16px; margin:0; }}
.lead {{ color:var(--muted); margin:0 0 24px; }}
code {{ font-family:ui-monospace,Consolas,monospace; font-size:.9em; direction:ltr; unicode-bidi:isolate; }}
td code, p code, li code {{ background:var(--code-bg); padding:1px 5px; border-radius:4px; }}
.toc {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(230px,1fr)); gap:8px; }}
.toc a {{ display:flex; gap:8px; align-items:center; padding:8px 10px; background:var(--surface); border:1px solid var(--border); border-radius:8px; color:var(--text); text-decoration:none; }}
.toc a:hover {{ border-color:var(--accent); }}
.kind {{ font-size:11px; font-weight:600; padding:2px 7px; border-radius:99px; border:1px solid currentColor; white-space:nowrap; }}
.k-dep{{color:var(--dep)}} .k-svc{{color:var(--svc)}} .k-sec{{color:var(--sec)}} .k-cm{{color:var(--cm)}} .k-pvc{{color:var(--pvc)}} .k-cron{{color:var(--cron)}} .k-hpa{{color:var(--hpa)}} .k-meta{{color:var(--meta)}}
.card {{ background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px 18px; margin:12px 0; scroll-margin-top:16px; }}
.card header {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; }}
.k8sname {{ color:var(--muted); font-size:13px; margin-inline-start:auto; }}
.card > p {{ margin:10px 0; }} .used {{ color:var(--muted); font-size:13px; }}
.wrap {{ overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; margin:8px 0; }}
th, td {{ text-align:start; padding:6px 8px; border-bottom:1px solid var(--border); vertical-align:top; }}
th {{ color:var(--muted); font-weight:600; font-size:12px; }}
.card table, .tbl {{ display:block; overflow-x:auto; }}
details {{ margin-top:8px; }} summary {{ cursor:pointer; color:var(--accent); font-size:14px; }}
pre {{ background:var(--code-bg); border-radius:8px; padding:12px; overflow-x:auto; font-size:13px; line-height:1.5; text-align:left; margin:8px 0 0; }}
.flow {{ background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:16px; overflow-x:auto; }}
.flow pre {{ background:none; padding:0; margin:0; }}
ul {{ padding-inline-start:20px; }}
.note {{ border-inline-start:3px solid var(--accent); padding:4px 12px; color:var(--muted); }}
</style>
</head>
<body>
<main>
<h1>ShopList Helm Chart</h1>
<p class="lead">מפה של <code>helm/shoplist</code>: הקבצים, המשאבים שהם יוצרים, ההגדרות, והחיבורים ביניהם.</p>

<h2>כל המשאבים</h2>
<div class="tbl"><table>
<thead><tr><th>משאב</th><th>ב-ShopList</th><th>למה</th></tr></thead>
<tbody>
<tr><td><span class="kind k-dep">Deployment</span></td><td>postgres, backend, stats, frontend</td><td>pods שתמיד רצים</td></tr>
<tr><td><span class="kind k-svc">Service</span></td><td>ארבעה: postgres, backend, stats, frontend</td><td>כתובת קבועה</td></tr>
<tr><td><span class="kind k-sec">Secret</span></td><td>postgres-secret</td><td>סיסמאות</td></tr>
<tr><td><span class="kind k-cm">ConfigMap</span></td><td>postgres-init</td><td>init.sql</td></tr>
<tr><td><span class="kind k-pvc">PVC</span></td><td>postgres-pvc, backup-pvc</td><td>נתונים שנשארים (עם keep)</td></tr>
<tr><td>resources</td><td>בכל container, כולל הגיבוי</td><td>מקום מובטח ותקרה</td></tr>
<tr><td><span class="kind k-cron">CronJob</span></td><td>backup</td><td>גיבוי כל לילה</td></tr>
<tr><td><span class="kind k-hpa">HPA</span></td><td>backend, כבוי כברירת מחדל</td><td>הגדלה לפי עומס</td></tr>
<tr><td>StatefulSet</td><td>לא בשימוש</td><td>postgres אחד עם ארונית אחת, Deployment מספיק</td></tr>
</tbody></table></div>

<h2>מבנה התיקייה</h2>
<div class="flow"><pre dir="ltr"><code>helm/shoplist/
├── Chart.yaml
├── values.yaml              # defaults
├── values-test.yaml         # overrides (-f)
└── templates/
    ├── postgres-secret.yml
    ├── postgres-configmap-init.yml
    ├── postgres-pvc.yml
    ├── postgres-deployment.yml
    ├── postgres-service.yml
    ├── backend-deployment.yml
    ├── backend-service.yml
    ├── backend-hpa.yml        # if backend.autoscaling.enabled
    ├── stats-deployment.yml
    ├── stats-service.yml
    ├── frontend-deployment.yml
    ├── frontend-service.yml
    ├── backup-pvc.yml         # if backup.enabled
    └── backup-cronjob.yml     # if backup.enabled</code></pre></div>

<h2>איך הכל מתחבר</h2>
<div class="flow"><pre dir="ltr"><code>browser ──► frontend Service (NodePort 30080) ──► frontend pod (nginx :80)
                                                      ├──► backend Service :5000 ──► backend pods (Flask)
                                                      │                                   │ DB_HOST=postgres
                                                      └──► stats Service :3000 ──► stats pod │
                                                                 BACKEND_URL=backend:5000    ▼
                                                                         postgres Service :5432 ──► postgres pod
                                                                                                       ├─ postgres-secret (envFrom)
                                                                                                       ├─ postgres-init   (/docker-entrypoint-initdb.d)
                                                                                                       └─ postgres-pvc    (/var/lib/postgresql/data)
backup CronJob (02:00) ──► Job ──► pod: pg_dump -h postgres ──► backup-pvc (/backup)
backend HPA (off) ──► scales backend Deployment by CPU</code></pre></div>
<p class="note">החיבורים הם לפי שם: <code>DB_HOST: postgres</code> הוא שם ה-Service, <code>claimName: postgres-pvc</code> הוא שם ה-PVC, ו-<code>app: backend</code> ב-selector חייב להיות זהה ל-label של ה-pod.</p>

<h2>values.yaml: כל ההגדרות</h2>
<div class="tbl"><table><thead><tr><th>מפתח</th><th>ברירת מחדל</th><th>הערה</th></tr></thead><tbody>{vrows}</tbody></table></div>
<details><summary>values.yaml המלא</summary><pre dir="ltr"><code>{e(src("values.yaml"))}</code></pre></details>
<p class="note">resources נכתב בפורמט requests → limits. CPU: <code>100m</code> היא עשירית ליבה ו-<code>1</code> היא ליבה שלמה. זיכרון: <code>Mi</code> = 1024×1024 בתים.</p>

<h2>הקבצים</h2>
<nav class="toc">{toc}</nav>
{"".join(cards)}

<h2>פקודות</h2>
<pre dir="ltr"><code># install / update (same command for both)
helm upgrade --install shop ./helm/shoplist -n shop-helm --create-namespace -f helm/shoplist/values-test.yaml

# check
helm lint ./helm/shoplist
helm template shop ./helm/shoplist --show-only templates/backend-deployment.yml
helm status shop -n shop-helm
helm list -A
kubectl get all,pvc,cronjob -n shop-helm

# demo: OOMKilled, then roll back
helm upgrade shop ./helm/shoplist -n shop-helm -f helm/shoplist/values-test.yaml --set backend.resources.limits.memory=20Mi
kubectl get pods -n shop-helm -w
kubectl describe pod -n shop-helm -l app=backend
helm rollback shop -n shop-helm

# demo: run the backup now
kubectl create job backup-now --from=cronjob/backup -n shop-helm
kubectl logs job/backup-now -n shop-helm</code></pre>

<h2>טעויות נפוצות שתוקנו</h2>
<ul>
<li><code>values.yml</code> במקום <code>values.yaml</code>: Helm לא טוען את הקובץ, ו-<code>.Values</code> יוצא ריק (<code>nil pointer</code>).</li>
<li><code>spec:</code> מוזח בתוך <code>metadata</code>, או חסר: <code>.metadata.replicas: field not declared in schema</code>.</li>
<li>שם מפתח שלא תואם ל-values (<code>postgres.db</code> במקום <code>postgres.database</code>): <code>b64enc: expected string</code>.</li>
<li>שכחת <code>-n shop-helm</code>: <code>release: not found</code>.</li>
<li><code>helm install</code> על שם שכבר בשימוש: <code>cannot reuse a name</code>. במקומו משתמשים ב-<code>helm upgrade --install</code>.</li>
</ul>
</main>
</body>
</html>
'''
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(page)
print("ok", len(page))
