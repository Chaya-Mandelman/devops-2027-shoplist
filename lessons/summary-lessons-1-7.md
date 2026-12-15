# סיכום שיעורים 1–7 | DevOps Course Summary (Lessons 1–7)

> מסמך אחד, בעברית עם מונחים באנגלית. בסוף: מה צריך להכיר לפני שיעורי הבית של שיעור 8.
> One document, Hebrew with the English terms you will see in the commands and YAML.

---

## מפת הדרך | The Big Picture

```
שיעור 1  DevOps + microservices         → למה בכלל
שיעור 2  Docker (image, container)      → לארוז סרוויס אחד
שיעור 3  Docker Compose                 → להריץ את כל ShopList על מחשב אחד
שיעור 4  Networks + Volumes             → איך containers מדברים ושומרים נתונים
שיעור 5  Kubernetes cluster             → ניהול containers על הרבה מחשבים
שיעור 6  ShopList ב-Kubernetes          → 12 קבצי YAML
שיעור 7  Helm + משאבים מתקדמים          → chart אחד, values, rollback
שיעור 8  CI/CD  (עכשיו)                 → רובוט שבונה ומעלה images אוטומטית
```

**ShopList** (האפליקציה לאורך כל הקורס):

```
Browser → frontend (Nginx :80) → backend (Flask :5000)  → postgres (:5432)
                               → stats (Node.js :3000) → backend
```

הדפדפן מדבר רק עם ה-frontend. אם stats נופל, המוצרים ממשיכים לעבוד.

---

## שיעור 1 — DevOps ומיקרו-סרוויסים

- **DevOps** = אחריות משותפת על הקוד, מהכתיבה ועד שהוא רץ אצל משתמשים. זו דרך עבודה, לא כלי.
- שלושה עקרונות: **אוטומציה**, **הכול כקוד** (Everything as Code), **שחרורים קטנים ותכופים**.
- מחזור חיים: Plan → Code → Build → Test → Release → Deploy → Operate → Monitor.
- **Monolith:** אפליקציה אחת. פשוט להתחיל, אבל באג אחד מפיל הכול.
- **Microservices:** שירותים קטנים שמדברים ברשת. כל אחד נפרס בנפרד, אבל יש יותר חלקים לנהל.
- לכל סרוויס סביבה משלו (שפה, גרסה, ספריות). **זו הבעיה ש-Docker פותר.**

---

## שיעור 2 — Docker: image, container, Dockerfile

| מושג | הסבר | אנלוגיה |
|---|---|---|
| **image** | תבנית סטטית לקריאה בלבד | מתכון |
| **container** | מופע רץ של image. תהליך מבודד שמשתף את ה-kernel | עוגה |
| **Dockerfile** | הוראות לבניית image | כתב המתכון |
| **layer cache** | כל הוראה היא שכבה. שכבה שלא השתנתה נלקחת מה-cache | |

- container ≠ מכונה וירטואלית: אין לו מערכת הפעלה משלו. קל ומהיר (שניות, מגה-בייטים).
- מחיקת container לא מוחקת את ה-image.

**Dockerfile של ה-backend** (הסדר חשוב בגלל ה-cache):

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .          # קודם רק התלויות
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .                    # רק אחר כך הקוד
EXPOSE 5000                      # תיעוד בלבד! לא פותח פורט
CMD ["python", "app.py"]
```

**למה הסדר הזה?** שינוי בקוד בונה מחדש רק את השכבה האחרונה. התקנת התלויות נשארת ב-cache.

**פקודות מרכזיות:**

```shell
docker run -d -p 8080:80 --name web nginx:1.30-alpine   # -d רקע, -p מחשב:container
docker ps / docker logs web / docker rm -f web / docker images
docker build -t shoplist-backend:local app/backend      # -t = שם:תגית
```

**נקודות שחשוב לזכור מהקוד:**
- סיסמאות לא בקוד: משתני סביבה (`os.environ`). Git זוכר הכול לנצח.
- `/health` endpoint: עונה "אני חי". Docker ו-Kubernetes משתמשים בו.
- האפליקציה מאזינה ל-**`0.0.0.0`** ולא ל-`localhost`, כי בתוך container `localhost` הוא ה-container עצמו.
- `EXPOSE` רק מתעד. `-p` הוא מה שבאמת פותח.
- בנטפרי: `pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org`.

---

## שיעור 3 — Docker Compose

- **Compose** מריץ כמה containers לפי קובץ אחד, `docker-compose.yml`: `docker compose up`.
- **Reverse proxy (Nginx):** כניסה אחת, ו-Nginx שולח כל בקשה לסרוויס הנכון.

| בקשה מהדפדפן | לאן |
|---|---|
| `/` | Nginx מגיש את `index.html` בעצמו |
| `/api/stats` | `stats:3000/stats` |
| `/api/...` | `backend:5000/...` (הלוכסן בסוף `proxy_pass` מוריד את `/api/`) |

- Nginx בוחר את ההתאמה **הארוכה ביותר** (`/api/stats` מנצח את `/api/`).
- **שם ה-service הוא הכתובת:** `backend` מוצא את `postgres` לפי השם, בלי IP.
- **volume:** אחסון מחוץ ל-container, כדי שהנתונים ישרדו.
- **healthcheck + `depends_on: condition: service_healthy`:** מחכים שהמסד *באמת* מוכן, לא רק שה-container עלה.
- ה-image של postgres מריץ קבצי SQL מ-`/docker-entrypoint-initdb.d/` **רק בהפעלה הראשונה**, כשהמסד ריק.
- רק ה-frontend חשוף החוצה (`ports: "8080:80"`). השאר פנימיים.

```shell
docker compose up --build        # בונה ומרים
docker compose ps                # מה רץ
docker compose stop stats        # מיקרו-סרוויס נפל, השאר ממשיכים
docker compose down              # מוחק containers + רשת, שומר volumes
docker compose down -v           # מוחק גם את הנתונים!  ⚠️
```

---

## שיעור 4 — רשתות ו-volumes

### רשתות
- בתוך container, **`localhost` = אני עצמי.** לכן backend לא מוצא את postgres ב-`localhost`.
- **`ports`** פותח דלת *מהמחשב פנימה*. בין containers באותה רשת מדברים לפי שם, בלי `ports`.

| סוג רשת | מצא לפי | מתי |
|---|---|---|
| bridge (ברירת מחדל) | IP בלבד | container בודד |
| רשת שיוצרים / Compose | **שם** (DNS פנימי) | כמה containers |
| host | רשת המחשב, בלי בידוד | כמעט אף פעם |
| none | אין רשת | משימה מבודדת |

Compose יוצר לבד רשת `<תיקייה>_default` (למשל `docker_default`).

### volumes

| סוג | מה זה | מתי |
|---|---|---|
| **named volume** | Docker מנהל, יש שם | מסד נתונים |
| **bind mount** | תיקייה/קובץ מהמחשב | קבצי הגדרות, קוד בפיתוח |
| **tmpfs** | בזיכרון בלבד | קבצים זמניים |

איך מבדילים ב-Compose: **רק שם** (`postgres-data:/var/...`) = named. **מתחיל ב-`./` או `../`** = bind mount.

| פקודה | containers | רשת | volumes |
|---|---|---|---|
| `stop` | נעצרים | נשארת | נשארים |
| `down` | נמחקים | נמחקת | **נשארים** |
| `down -v` | נמחקים | נמחקת | **נמחקים** |

**Multi-stage build:** כמה `FROM` ב-Dockerfile. בונים בשלב אחד, ומעתיקים לשלב האחרון רק את התוצאה. image קטן ובטוח יותר.

---

## שיעור 5 — Kubernetes: מה זה cluster

**למה לא רק Compose?** Compose לא מרים שוב כשמשהו נופל, לא מגדיל לבד, ועובד על מחשב אחד. **Kubernetes (K8s) לא מחליף Docker.** הוא שכבת ניהול מעל containers.

### Imperative מול Declarative
- **Imperative:** "תעשה עכשיו" (`docker run`).
- **Declarative:** "ככה זה צריך להיות" (`replicas: 3`). Kubernetes משווה כל הזמן **רצוי מול בפועל** ומתקן (לולאת בקרה, כמו טרמוסטט).

### הרכיבים

| Control plane (ההנהלה) | תפקיד |
|---|---|
| **API server** | הכניסה היחידה. כולם מדברים דרך כאן |
| **etcd** | מסד הנתונים של ה-cluster (לא של האפליקציה!) |
| **scheduler** | מחליט על איזה node ירוץ pod חדש |
| **controller manager** | לולאת הבקרה: רצוי מול בפועל |

| Worker node (המטבח) | תפקיד |
|---|---|
| **kubelet** | מריצה את מה שמשובץ ל-node, ומדווחת |
| **container runtime** | מריץ containers |
| **kube-proxy** | מנתב בקשות של Service ל-pods |

### אוצר מילים
- **Pod:** היחידה הקטנה ביותר. ה-IP שלו משתנה. לא מריצים pod לבד.
- **Deployment → ReplicaSet → Pods:** "3 עותקים, תמיד". מזהה pods לפי **label**.
- **Service:** שם וכתובת קבועים לקבוצת pods.
- **Namespace:** מחלקה בתוך ה-cluster. **הטעות הכי נפוצה: לשכוח `-n shoplist`.**

| סוג Service | מי מגיע |
|---|---|
| ClusterIP (ברירת מחדל) | רק מתוך ה-cluster |
| NodePort | מהמחשב, פורט 30000–32767 |
| LoadBalancer | מהאינטרנט (ענן) |

| Docker Compose | Kubernetes |
|---|---|
| service | Deployment |
| השם הוא הכתובת | Service |
| `ports` | NodePort / LoadBalancer |
| named volume | PersistentVolumeClaim |
| `environment` | ConfigMap + Secret |
| `healthcheck` | readinessProbe |
| `up` / `ps` | `kubectl apply` / `get` |

### מה נופל, ומי מתקן
container קרס → kubelet. pod נמחק → controller manager יוצר חדש. node נפל → pods עולים על node אחר (לא אפשרי ב-cluster של node אחד).

**מקומי מול ענן:** מקומי (Docker Desktop) = node אחד, חינם, רואה images מקומיים. ענן (EKS/AKS/GKE) = הרבה nodes, ההנהלה מנוהלת, LoadBalancer, images רק מ-**registry**.

---

## שיעור 6 — ShopList ב-Kubernetes

**המשפט של היום: ה-pod זמני. כל מה שחשוב גר מחוץ לו.**

### מבנה כל קובץ YAML: ארבע קומות
```yaml
apiVersion: v1        # איזו גרסת API
kind: Service         # מה זה
metadata:             # שם + namespace
  name: backend
  namespace: shoplist
spec:                 # המצב הרצוי
```

### ארבע שאלות לכל קובץ
1. מה זה? (`kind`) 2. איך קוראים לו? (`name`) 3. מה הוא רוצה? (`spec`) 4. **את מי הוא מוצא ומי מוצא אותו?** (selector, names)

> קבצים ב-K8s מחוברים **בשמות**. כשמשהו לא עובד, כמעט תמיד שם כתוב קצת אחרת בשני מקומות.

### המשאבים ולמה הם קיימים

| משאב | בעיה שהוא פותר |
|---|---|
| **Namespace** | לא לערבב הכול ב-`default` |
| **Deployment** | pod לבד מת ולא קם |
| **Service** | ה-IP של pod משתנה. נותן שם קבוע |
| **ConfigMap** | הגדרות / קבצים (כמו `init.sql`) בלי לבנות image מחדש. **טקסט גלוי** |
| **Secret** | מידע רגיש. ערכים ב-**base64** |
| **PVC** (PersistentVolumeClaim) | דיסק שנשאר אחרי שה-pod נמחק |
| **readinessProbe** | Service לא שולח בקשות ל-pod שעוד לא מוכן. מחליף `depends_on` |

- **Label / selector:** `app: backend` על ה-pod, והשירות מוצא pods לפיו. לא תואם? Service בלי endpoints (`kubectl get endpoints`).
- **Secret: base64 הוא לא הצפנה!** ההגנה האמיתית: הרשאות (RBAC), הצפנת etcd, ולא לעשות commit לסיסמה אמיתית.
- **PVC → PV → StorageClass:** הבקשה, האחסון, והמייצר (`hostpath` ב-Docker Desktop). מחיקת pod לא מוחקת נתונים. `kubectl delete pvc` כן (זה ה-`down -v` של K8s).
- **שלושה פורטים ב-Service:** `nodePort` (30080, הדלת על ה-node) / `port` (השלוחה של ה-Service) / `targetPort` (הפורט ב-container).
- **readiness מול liveness:** readiness = "מוכנה לקבל לקוחות?" (מוציא מה-endpoints). liveness = "חיה?" (מפעיל מחדש). **liveness לא בודק תלויות** (כמו מסד נתונים).
- `imagePullPolicy: Never` ב-cluster המקומי: להשתמש ב-image שבנינו במחשב.
- **Ingress:** כניסה אחת ל-cluster שמנתבת לפי host/path. בלי Ingress Controller הקובץ לא עושה כלום.

### פקודות

```shell
kubectl apply -f kubernetes/<file>.yml     # declarative
kubectl get pods -n shoplist -w            # -w = watch
kubectl logs deployment/backend -n shoplist
kubectl describe pod -n shoplist -l app=backend
kubectl get endpoints -n shoplist
kubectl delete pod -n shoplist -l app=postgres   # הנתונים שורדים בזכות ה-PVC
```

| Compose | Kubernetes |
|---|---|
| `up -d` | `kubectl apply -f kubernetes/` |
| `ps` | `kubectl get pods -n shoplist` |
| `logs backend` | `kubectl logs deployment/backend -n shoplist` |
| `down` | `kubectl delete deployment,service --all -n shoplist` |
| `down -v` | `kubectl delete pvc postgres-pvc -n shoplist` |

האפליקציה נגישה ב-**`http://localhost:30080`**.

---

## שיעור 7 — Helm ומשאבים מתקדמים

**הבעיה:** 12 קבצים עם ערכים כתובים ידנית (namespace ב-11 קבצים, nodePort, replicas, סיסמה). הרבה סביבות = קבצים כמעט זהים. אין "ביטול".

**Helm = מנהל חבילות של Kubernetes.** (`pip` → ספריות, `winget` → תוכנות, `helm` → אפליקציות שלמות ב-K8s)

> **המשפט של היום: התבנית קבועה. מה שמשתנה, גר ב-values.**

| מושג | הסבר |
|---|---|
| **chart** | התבנית: תיקייה (`Chart.yaml`, `values.yaml`, `templates/`) |
| **values** | הערכים שממלאים את החורים |
| **release** | התקנה אחת של chart, עם שם. מ-chart אחד אפשר כמה releases |
| **revision** | מספר גרסה של release. כל install/upgrade/rollback יוצר אחד חדש |

**`version` מול `appVersion`** ב-`Chart.yaml`: גרסת התבנית מול גרסת האפליקציה.

### התחביר
```yaml
replicas: {{ .Values.backend.replicas }}        # מ-values.yaml
namespace: {{ .Release.Namespace }}              # מ-flag של -n
POSTGRES_PASSWORD: {{ .Values.postgres.password | b64enc | quote }}   # pipe
{{- if .Values.backup.enabled }} ... {{- end }}  # תנאי
```

- שגיאת כתיב בסוף הכתובת (`.replica`) **לא נותנת שגיאה**, רק ערך ריק. תמיד לבדוק עם `helm template`.
- למה `image` מפוצל ל-`repository` ו-`tag`? **כי בשיעור 8 ה-pipeline משנה רק את ה-tag.**
- `nodePort` חייב להיות חור: הוא אחד לכל ה-cluster. שתי התקנות באותו nodePort = `provided port is already allocated`.
- **Helm נוגע רק במשאבים עם מדבקת הבעלות שלו.** משאב שנוצר עם `kubectl apply` ייכשל: `exists and cannot be imported`.
- ההיסטוריה נשמרת **ב-cluster**, כ-Secret בשם `sh.helm.release.v1.<name>.v<N>`.
- `helm.sh/resource-policy: keep` על PVC: `helm uninstall` לא מוחק אותו (והנתונים נשארים).

### סדר עדיפויות של values (האחרון מנצח)
`values.yaml` בתוך ה-chart  <  `-f קובץ`  <  `--set`

> ב-**upgrade**, כל ערך שלא העברת שוב **חוזר לברירת המחדל**. לכן שומרים ערכים קבועים בקובץ `-f`, לא ב-`--set`.

### פקודות Helm

```shell
helm lint ./helm/shoplist                      # בדיקת תקינות (מגיהה)
helm template shop ./helm/shoplist -n shop     # מה יגיע ל-cluster, בלי להתקין
helm install shop ./helm/shoplist -n shop --create-namespace
helm upgrade shop ./helm/shoplist -n shop -f values-test.yaml
helm upgrade --install shop ...                # אין? התקן. יש? עדכן. (מתאים ל-pipeline!)
helm list -A / helm status shop -n shop / helm get values shop -n shop
helm history shop -n shop
helm rollback shop 2 -n shop                   # יוצר revision חדש, לא מוחק היסטוריה
helm uninstall shop -n shop
```

**אל תערבבו:** release של Helm משנים רק דרך Helm. `kubectl edit/scale` לא נרשם, וה-upgrade הבא ידרוס אותו.

**למה האפליקציה לא נפלה כשעשינו upgrade שבור?** rolling update + readinessProbe: pod חדש לא מוכן, אז הישנים לא יורדים.

### משאבים מתקדמים

| משאב | מה הוא עושה |
|---|---|
| **requests / limits** | requests = מקום **מובטח** (ה-scheduler משתמש בו). limits = **תקרה**. CPU חורג → מואט. זיכרון חורג → **`OOMKilled`** |
| **Job** | משימה שרצה פעם אחת עד הצלחה (`Completed` זה טוב) |
| **CronJob** | Job לפי לוח זמנים (`0 2 * * *` = כל לילה ב-02:00, **שעון UTC**). ב-ShopList: גיבוי `pg_dump` |
| **StatefulSet** | pods עם שם קבוע (`postgres-0`) וארונית לכל pod. למסדי נתונים מרובי עותקים. ב-ShopList לא בשימוש |
| **HPA** | מגדיל/מקטין replicas לפי עומס. **דורש requests ו-`metrics-server`**. כבוי ב-chart שלנו |

יחידות: `100m` = עשירית ליבה. `128Mi` = 128 מגה. ב-chart אפשר לכבות/להדליק משאב עם `if`.

**Helm בעולם האמיתי:** charts מוכנים ב-**Artifact Hub** (`helm repo add`, `helm show values`). אלטרנטיבה: Kustomize (בלי חורים, בלי היסטוריה).

---

## מה לקחת לשיעור 8 (CI/CD) ולשיעורי הבית

שיעורי הבית של שיעור 8 נשענים ישירות על החומר הזה:

| בשיעורי הבית | נשען על |
|---|---|
| `helm lint` ב-pipeline (ד2) | שיעור 7: `helm lint` |
| בדיקות syntax ל-backend ו-stats (ד2) | שיעורים 2–3: Python (Flask) ו-Node.js |
| שלושה images: backend, stats, frontend (ד4) | שיעורים 2–3: Dockerfile לכל סרוויס |
| `ghcr.io` = **registry** (ד4, ד6) | שיעור 5: בענן images באים רק מ-registry |
| תגית של commit ולא `latest` (ד6) | שיעור 7: `image.tag` מפוצל ב-values |
| `helm upgrade --install` עם `values-registry.yaml` (ד6) | שיעור 7: `-f`, `--set`, סדר עדיפויות |
| `imagePullPolicy` ב-registry | שיעור 6: `Never` היה רק לcluster מקומי. עם registry צריך להחליף |
| package פרטי → `ErrImagePull` (ד6) | שיעור 6: `ImagePullBackOff` / `ErrImageNeverPull` |
| `helm history shop -n shop` (ד6) | שיעור 7: revisions |
| ללא סיסמה ב-workflow (ד7) | שיעור 2 ו-6: סודות לא בקוד, Secret ≠ הצפנה |

**מושגי שיעור 8 החדשים** (מהמדריך של שיעור 8): CI, Continuous Delivery מול Deployment, workflow / job / step / runner, `uses` מול `run`, `needs`, `matrix`, `permissions`, `GITHUB_TOKEN`, `secrets`, ו-`$GITHUB_STEP_SUMMARY`. לקרוא את `lessons/08-cicd-pipeline/guide.md` לפני שמתחילות.

---

## טבלת "מה עושים כשזה לא עובד" | Quick Troubleshooting

| תסמין | סיבה סבירה |
|---|---|
| `No resources found` | שכחת `-n <namespace>` |
| `ErrImageNeverPull` | ה-image לא נבנה, או שהשם/התג לא זהה |
| `ErrImagePull` / `ImagePullBackOff` | image לא קיים ב-registry, תגית שגויה, או package פרטי |
| `CrashLoopBackOff` | `kubectl logs` — סיסמה, Secret או תלות חסרה |
| pod `0/1` | readinessProbe נכשל: `kubectl describe pod` |
| Service לא עונה | selector לא תואם ל-label: `kubectl get endpoints` |
| `error converting YAML` | Tab או הזחה שגויה. רווחים בלבד |
| `provided port is already allocated` | `nodePort` תפוס |
| `relation "products" does not exist` | `init.sql` רץ רק על volume ריק |
| `OOMKilled` | `limits.memory` נמוך מדי |
| `<unknown>` ב-HPA | אין `metrics-server` או אין `requests.cpu` |

---

## ששת הכללים שחוזרים לאורך כל הקורס

1. **סיסמאות לא בקוד ולא ב-Git.**
2. **השם הוא הכתובת** (Compose service, K8s Service).
3. **מוציאים את מה שחשוב מחוץ ל-container/pod:** volume / PVC / ConfigMap / Secret.
4. **Declarative:** מתארים מה צריך להיות, והמערכת דואגת.
5. **תמיד בודקים לפני שמתקינים:** `docker compose config`, `--dry-run`, `helm lint`, `helm template`.
6. **כל מה שקבוע בקובץ ב-Git, לא בפקודה שנשכחת.**
