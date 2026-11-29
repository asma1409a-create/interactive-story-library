# مكتبة القصص المصورة التفاعلية للأطفال

مشروع تعليمي جماعي لأربع طالبات يتعلمن Python. ستطوّر الطالبات مكتبة قصص مصورة بواجهة Tkinter، مع تطبيق البرمجة كائنية التوجه (OOP)، واستخدام JSON لحفظ بيانات القصص وPillow للتعامل مع الصور. يُستخدم Git وGitHub لتنظيم العمل المشترك.

## هيكل المشروع

- `main.py` نقطة بدء التطبيق مستقبلًا.
- `library.py` لإدارة مكتبة القصص.
- `reader.py` لعرض القصص.
- `quiz.py` لاختبارات الفهم.
- `data/stories.json` يبدأ بقائمة فارغة تُضاف إليها بيانات القصص لاحقًا.
- `assets/images/` مجلد الصور. يحفظ الملف الفارغ `.gitkeep` المجلد ضمن Git إلى أن تُضاف الصور.
- `requirements.txt` يضم Pillow. لتثبيتها عند الحاجة، شغّلن `python -m pip install -r requirements.txt` من داخل المشروع.
- `.gitignore` يستبعد ملفات Python المؤقتة ومجلدات البيئة الافتراضية المحلية.

ملفات Python الأربعة فارغة في هذه المرحلة. تمت تهيئة Git محليًا باستخدام `git init -b main`.

## إنشاء مستودع خاص وربطه بالمشروع

1. تسجّل إحدى الطالبات الدخول إلى حسابها الشخصي على GitHub وتختار **New repository** من قائمة **+**.
2. تكتب اسم المستودع `interactive-story-library` وتختار **Private**. تترك خيارات إضافة README و.gitignore والترخيص دون تحديد ليبدأ المستودع فارغًا، ثم تضغط **Create repository**.
3. تنسخ رابط **HTTPS** للمستودع الجديد. من الطرفية داخل مجلد المشروع، تشغّل الأوامر التالية بعد استبدال `OWNER` باسم حسابها. يربط الأمر الأول المستودع المحلي بعنوان GitHub تحت الاسم `origin`، ويعرض الأمر الثاني العنوان للتحقق منه.

   ```powershell
   git remote add origin https://github.com/OWNER/interactive-story-library.git
   git remote -v
   ```

4. تحفظ النسخة الأولى محليًا. يجهّز `git add .` الملفات للحفظ، ويعرض `git status` القائمة لمراجعتها، ثم يسجّل `git commit` النسخة. إذا طلب Git اسمًا وبريدًا، تضبطهما لهذا المستودع عبر `git config user.name "اسمك"` و`git config user.email "بريدك"` ثم تعيد أمر الحفظ.

   ```powershell
   git add .
   git status
   git commit -m "Set up project structure"
   ```

5. **بعد موافقتك على الرفع فقط**، يشغّل مالك المستودع الأمر التالي لإرسال الفرع `main` إلى GitHub. إذا ظهر طلب تسجيل الدخول، يتبع تعليمات GitHub لإكماله.

   ```powershell
   git push -u origin main
   ```

[دليل GitHub لرفع مشروع محلي](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)

## دعوة الطالبات الثلاث

1. تفتح مالكة المستودع صفحته على GitHub وتنتقل إلى **Settings**، ثم **Collaborators** ضمن **Access**.
2. تضغط **Add people**، وتبحث باسم حساب الطالبة الأولى، وتختار الحساب الصحيح وتؤكد الدعوة. تكرر الخطوة للطالبتين الأخريين.
3. تقبل كل طالبة دعوتها من حسابها. بعد قبول الدعوة ورفع النسخة الأولى، تنسخ كل طالبة رابط **HTTPS** وتشغّل الأمر التالي من المجلد الذي تريد وضع المشروع فيه، مع استبدال `OWNER` باسم حساب المالكة.

   ```powershell
   git clone https://github.com/OWNER/interactive-story-library.git
   ```

[دليل GitHub لدعوة المتعاونات](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository)
