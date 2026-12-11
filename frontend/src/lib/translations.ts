"use client";

export type Language = "en" | "ar";

const LANGUAGE_STORAGE_KEY = "aqvera_ui_language";

export function getStoredLanguage(): Language {
  if (typeof window === "undefined") return "en";
  const stored = localStorage.getItem(LANGUAGE_STORAGE_KEY);
  if (stored === "en" || stored === "ar") return stored;
  return "en";
}

export function setStoredLanguage(language: Language): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(LANGUAGE_STORAGE_KEY, language);
  document.documentElement.lang = language;
  document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
}

export interface Translations {
  language: Language;
  setLanguage: (language: Language) => void;
  t: (key: string, params?: Record<string, string | number>) => string;
  isRTL: boolean;
}

const dictionary: Record<Language, Record<string, string>> = {
  en: {
    // --- Onboarding ---
    "onboarding.title": "Academic onboarding",
    "onboarding.step": "Step {{current}} of {{total}}",
    "onboarding.steps_saved": "{{current}} of {{total}} steps saved",
    "onboarding.skip_for_now": "Skip for now",
    "onboarding.skip_this_step": "Skip this step",
    "onboarding.previous": "Previous",
    "onboarding.continue": "Continue",
    "onboarding.finish": "Finish",
    "onboarding.edit_in_settings": "Not ready to finish? Edit your profile anytime in Settings",
    "onboarding.profile_complete": "Academic profile complete",
    "onboarding.profile_complete_desc":
      "Your preferences are saved and will personalize your learning experience. You can edit them anytime from Settings.",
    "onboarding.go_dashboard": "Go to dashboard",
    "onboarding.open_courses": "Open course library",
    "onboarding.loading": "Loading your profile…",

    // Step titles
    "onboarding.step.education": "Education",
    "onboarding.step.academic-info": "Academic Information",
    "onboarding.step.interests": "Academic Interests",
    "onboarding.step.learning-goals": "Learning Goals",
    "onboarding.step.learning-preferences": "Learning Preferences",
    "onboarding.step.study-habits": "Study Habits",

    // Step descriptions
    "onboarding.desc.education": "Tell us about your current education level and institution.",
    "onboarding.desc.academic-info": "Your faculty, department, year, and subjects help us tailor recommendations.",
    "onboarding.desc.interests": "Which academic fields interest you most?",
    "onboarding.desc.learning-goals": "What do you want to achieve with AQVERA?",
    "onboarding.desc.learning-preferences": "How do you prefer to learn and be taught?",
    "onboarding.desc.study-habits": "How much time do you have for studying each day?",

    // Education
    "onboarding.field.education_level": "Current education level",
    "onboarding.school": "School student",
    "onboarding.university": "University student",
    "onboarding.postgraduate": "Postgraduate student",
    "onboarding.independent": "Independent learner",
    "onboarding.other": "Other",
    "onboarding.field.country": "Country (optional)",
    "onboarding.field.institution_name": "Institution name (optional)",
    "onboarding.field.school_name": "School / institution name (optional)",
    "onboarding.placeholder.country": "e.g. Egypt, Saudi Arabia, United Kingdom",
    "onboarding.placeholder.institution": "e.g. Cairo University, Al-Azhar University",
    "onboarding.placeholder.school": "e.g. Cairo American College",

    // Academic info
    "onboarding.field.faculty": "Faculty or school",
    "onboarding.field.department": "Department / major / specialization",
    "onboarding.field.academic_year": "Current academic year",
    "onboarding.field.subjects": "Current subjects or courses",
    "onboarding.placeholder.faculty": "e.g. Faculty of Engineering, Faculty of Arts",
    "onboarding.placeholder.department": "e.g. Computer Science, Mechanical Engineering",
    "onboarding.placeholder.year": "Select your year",
    "onboarding.placeholder.subjects": "e.g. Calculus I, Physics 101, English Composition",
    "onboarding.subjects.separator_hint": "Separate subjects with commas.",
    "onboarding.subjects.count": "{{count}} subject(s): {{list}}",
    "onboarding.academic_info.non_university":
      "Faculty, department, and academic year are shown for university and postgraduate students. Since you selected \"{{level}}\", these fields are not applicable.",

    // Interests
    "onboarding.field.interests": "Select all academic fields that interest you. These help AQVERA recommend relevant courses and topics.",
    "onboarding.interests.selected": "{{count}} selected.",

    // Learning goals
    "onboarding.field.goals": "What are your main learning goals? Select all that apply.",
    "onboarding.goals.selected": "{{count}} selected.",

    // Learning preferences
    "onboarding.field.language": "Preferred explanation language",
    "onboarding.field.explanation_prefs": "Preferred explanation styles",
    "onboarding.explanation_prefs.hint": "Select all that apply.",
    "onboarding.explanation_prefs.count": "{{count}} selected.",
    "onboarding.field.teaching_interaction": "Preferred teaching interaction",
    "onboarding.language.english": "English",
    "onboarding.language.arabic": "العربية (Arabic)",
    "onboarding.language.mixed": "Arabic + English",
    "onboarding.language.auto": "Automatic adaptation",

    // Study habits
    "onboarding.field.daily_study_time": "Available daily study time",
    "onboarding.field.study_plan": "Study planning preference",

    // Validation
    "onboarding.error.education_level": "Please select your education level.",
    "onboarding.error.institution_name": "Please enter your institution name.",
    "onboarding.error.faculty": "Please enter your faculty or school.",
    "onboarding.error.department": "Please enter your department or major.",
    "onboarding.error.academic_year": "Please select your academic year.",
    "onboarding.error.interests": "Please select at least one field of interest.",
    "onboarding.error.goals": "Please select at least one learning goal.",
    "onboarding.error.language": "Please select your preferred explanation language.",
    "onboarding.error.explanation_prefs": "Please select at least one explanation preference.",
    "onboarding.error.teaching_interaction": "Please select your preferred teaching interaction.",
    "onboarding.error.daily_study_time": "Please select your available daily study time.",
    "onboarding.error.study_plan": "Please select your study planning preference.",
    "onboarding.error.save": "Could not save this step. Please try again.",
    "onboarding.error.complete": "Could not complete onboarding.",
    "onboarding.error.load": "We could not load your profile. You can still continue.",

    // --- Settings academic profile ---
    "settings.academic_profile": "Academic profile",
    "settings.edit_profile": "Edit profile",
    "settings.save_academic_profile": "Save academic profile",
    "settings.cancel": "Cancel",
    "settings.saved": "Your academic profile was saved.",
    "settings.error": "Could not save academic profile.",
    "settings.field.education_level": "Education level",
    "settings.field.country": "Country (optional)",
    "settings.field.institution_name": "Institution name (optional)",
    "settings.field.faculty": "Faculty or school (optional)",
    "settings.field.department": "Department / major (optional)",
    "settings.field.academic_year": "Academic year (optional)",
    "settings.field.subjects": "Subjects or courses (optional)",
    "settings.field.interests": "Academic interests (optional)",
    "settings.field.preferred_language": "Preferred explanation language",
    "settings.field.daily_study_time": "Daily study time",
    "settings.field.study_plan": "Study plan preference",
    "settings.subjects.hint": "Separate subjects with commas.",

    // --- Adaptive teaching ---
    "adaptive.title": "Adaptive teaching",
    "adaptive.exit": "Exit",
    "adaptive.phase": "Phase: {{phase}}",
    "adaptive.start_session": "Start adaptive session",
    "adaptive.no_session": "Start an adaptive learning session for this course.",
    "adaptive.comprehension_check": "Comprehension check",
    "adaptive.submit_answer": "Submit answer",
    "adaptive.skip": "Skip",
    "adaptive.try_another": "Try another question",
    "adaptive.continue": "Continue",
    "adaptive.exit_loop": "Exit loop",
    "adaptive.close": "Close",
    "adaptive.diagnosis": "Diagnosis",
    "adaptive.correct": "Correct",
    "adaptive.partially_correct": "Partially correct",
    "adaptive.incorrect": "Incorrect",
    "adaptive.adapted_explanation": "Adapted explanation",
    "adaptive.session_complete": "Session complete.",
    "adaptive.session_complete_desc":
      "Your learning evidence has been recorded. Mastery was updated through validated assessment results only.",
    "adaptive.sources": "Sources",
    "adaptive.error": "Failed to load question.",
    "adaptive.answer_label": "Your answer",
    "adaptive.answer_placeholder": "Type your answer…",
    "adaptive.retry_error": "Failed to submit answer.",
  },
  ar: {
    // --- Onboarding ---
    "onboarding.title": "التعريف الأكاديمي",
    "onboarding.step": "الخطوة {{current}} من {{total}}",
    "onboarding.steps_saved": "تم حفظ {{current}} من {{total}} خطوات",
    "onboarding.skip_for_now": "تخطي مؤقتاً",
    "onboarding.skip_this_step": "تخطي هذه الخطوة",
    "onboarding.previous": "السابق",
    "onboarding.continue": "متابعة",
    "onboarding.finish": "إنهاء",
    "onboarding.edit_in_settings": "ليست جاهزاً للانتهاء؟ يمكنك تعديل ملفك الشخصي في الإعدادات في أي وقت.",
    "onboarding.profile_complete": "اكتمل الملف الأكاديمي",
    "onboarding.profile_complete_desc":
      "تم حفظ تفضيلاتك وسيتم تخصيص تجربة تعلمك بناءً عليها. يمكنك تعديلها في الإعدادات في أي وقت.",
    "onboarding.go_dashboard": "الذهاب إلى لوحة القيادة",
    "onboarding.open_courses": "فتح مكتبة المساقات",
    "onboarding.loading": "جاري تحميل ملفك الشخصي…",

    // Step titles
    "onboarding.step.education": "المستوى التعليمي",
    "onboarding.step.academic-info": "المعلومات الأكاديمية",
    "onboarding.step.interests": "المجالات الأكاديمية",
    "onboarding.step.learning-goals": "أهداف التعلم",
    "onboarding.step.learning-preferences": "تفضيلات التعلم",
    "onboarding.step.study-habits": "عادات الدراسة",

    // Step descriptions
    "onboarding.desc.education": "أخبرنا عن مستواك التعليمي الحالي ومؤسستك.",
    "onboarding.desc.academic-info": "تساعدنا كليتك وقسمك وسنتك وموادك في تخصيص التوصيات.",
    "onboarding.desc.interests": "ما هي المجالات الأكاديمية التي تهمك أكثر؟",
    "onboarding.desc.learning-goals": "ما الذي ترغب في تحقيقه باستخدام AQVERA؟",
    "onboarding.desc.learning-preferences": "كيف تفضل التعلم والتعليم؟",
    "onboarding.desc.study-habits": "كم الوقت الذي تخصصه للدراسة يومياً؟",

    // Education
    "onboarding.field.education_level": "المستوى التعليمي الحالي",
    "onboarding.school": "طالب مدرسة",
    "onboarding.university": "طالب جامعة",
    "onboarding.postgraduate": "طالب دراسات عليا",
    "onboarding.independent": "مستقل",
    "onboarding.other": "أخرى",
    "onboarding.field.country": "البلد (اختياري)",
    "onboarding.field.institution_name": "اسم المؤسسة (اختياري)",
    "onboarding.field.school_name": "اسم المدرسة / المؤسسة (اختياري)",
    "onboarding.placeholder.country": "مثال: مصر، المملكة العربية السعودية، المملكة المتحدة",
    "onboarding.placeholder.institution": "مثال: جامعة القاهرة، جامعة الأزهر",
    "onboarding.placeholder.school": "مثال: المدرسة الأمريكية بالقاهرة",

    // Academic info
    "onboarding.field.faculty": "الكلية أو المدرسة",
    "onboarding.field.department": "القسم / التخصص",
    "onboarding.field.academic_year": "السنة الدراسية الحالية",
    "onboarding.field.subjects": "المواد أو المساقات الحالية",
    "onboarding.placeholder.faculty": "مثال: كلية الهندسة، كلية الآداب",
    "onboarding.placeholder.department": "مثال: علوم الحاسب، الهندسة الميكانيكية",
    "onboarding.placeholder.year": "اختر سنتك",
    "onboarding.placeholder.subjects": "مثال: حساب تكاملي I، فيزياء 101، تكوين إنجليزي",
    "onboarding.subjects.separator_hint": "فصل المواد بفواصل.",
    "onboarding.subjects.count": "{{count}} مادة: {{list}}",
    "onboarding.academic_info.non_university":
      "تُظهر الكلية والقسم والسنة الدراسية لطلبة الجامعات والدراسات العليا. بما أنك اخترت \"{{level}}\"، هذه الحقول غير قابلة للتطبيق.",

    // Interests
    "onboarding.field.interests": "اختر جميع المجالات الأكاديمية التي تهمك. تساعد هذه AQVERA في التوصية بمساقات ومواضيع ملائمة.",
    "onboarding.interests.selected": "تم تحديد {{count}}.",

    // Learning goals
    "onboarding.field.goals": "ما هي أهدافك التعليمية الرئيسية؟ اختر كل ما ينطبق.",
    "onboarding.goals.selected": "تم تحديد {{count}}.",

    // Learning preferences
    "onboarding.field.language": "اللغة المفضلة للشرح",
    "onboarding.field.explanation_prefs": "أساليب الشرح المفضلة",
    "onboarding.explanation_prefs.hint": "اختر كل ما ينطبق.",
    "onboarding.explanation_prefs.count": "تم تحديد {{count}}.",
    "onboarding.field.teaching_interaction": "تفاعل التعليم المفضل",
    "onboarding.language.english": "الإنجليزية",
    "onboarding.language.arabic": "العربية (Arabic)",
    "onboarding.language.mixed": "العربية والإنجليزية",
    "onboarding.language.auto": "تكيف تلقائي",
    "onboarding.ti.explain_first_test_me": "اشرح أولاً، ثم اختبرني",
    "onboarding.ti.ask_questions_during": "اطرح أسئلة أثناء الشرح",
    "onboarding.ti.explain_check_after_topic": "اشرح وتحقق من فهمي بعد كل موضوع",
    "onboarding.ti.adapt_automatically": "اضبط النهج تلقائياً",

    // Study habits
    "onboarding.field.daily_study_time": "الوقت المتاح للدراسة يومياً",
    "onboarding.field.study_plan": "تفضيل خطة الدراسة",

    // Validation
    "onboarding.error.education_level": "الرجاء اختيار مستوى تعليمك.",
    "onboarding.error.institution_name": "الرجاء إدخال اسم المؤسسة.",
    "onboarding.error.faculty": "الرجاء إدخال كليتك أو مدرستك.",
    "onboarding.error.department": "الرجاء إدخال قسمك أو تخصصك.",
    "onboarding.error.academic_year": "الرجاء اختيار سنتك الدراسية.",
    "onboarding.error.interests": "الرجاء اختيار مجال اهتمام واحد على الأقل.",
    "onboarding.error.goals": "الرجاء اختيار هدف تعليمي واحد على الأقل.",
    "onboarding.error.language": "الرجاء اختيار لغتك المفضلة للشرح.",
    "onboarding.error.explanation_prefs": "الرجاء اختيار أسلوب شرح واحد على الأقل.",
    "onboarding.error.teaching_interaction": "الرجاء اختيار تفاعل التعليم المفضل.",
    "onboarding.error.daily_study_time": "الرجاء اختيار وقت دراستك اليومي المتاح.",
    "onboarding.error.study_plan": "الرجاء اختيار تفضيل خطة الدراسة.",
    "onboarding.error.save": "تعذر حفظ هذه الخطوة. يرجى المحاولة مرة أخرى.",
    "onboarding.error.complete": "تعذر إكمال التعريف.",
    "onboarding.error.load": "تعذر تحميل ملفك الشخصي. يمكنك المتابعة على أي حال.",

    // --- Settings academic profile ---
    "settings.academic_profile": "الملف الأكاديمي",
    "settings.edit_profile": "تعديل الملف",
    "settings.save_academic_profile": "حفظ الملف الأكاديمي",
    "settings.cancel": "إلغاء",
    "settings.saved": "تم حفظ ملفك الأكاديمي.",
    "settings.error": "تعذر حفظ الملف الأكاديمي.",
    "settings.field.education_level": "المستوى التعليمي",
    "settings.field.country": "البلد (اختياري)",
    "settings.field.institution_name": "اسم المؤسسة (اختياري)",
    "settings.field.faculty": "الكلية أو المدرسة (اختياري)",
    "settings.field.department": "القسم / التخصص (اختياري)",
    "settings.field.academic_year": "السنة الدراسية (اختياري)",
    "settings.field.subjects": "المواد أو المساقات (اختياري)",
    "settings.field.interests": "المجالات الأكاديمية (اختياري)",
    "settings.field.preferred_language": "اللغة المفضلة للشرح",
    "settings.field.daily_study_time": "وقت الدراسة اليومي",
    "settings.field.study_plan": "خطة الدراسة المفضلة",
    "settings.subjects.hint": "فصل المواد بفواصل.",

    // --- Adaptive teaching ---
    "adaptive.title": "التعليم التكيفي",
    "adaptive.exit": "خروج",
    "adaptive.phase": "المرحلة: {{phase}}",
    "adaptive.start_session": "بدء جلسة تعليمية تكيفيّة",
    "adaptive.no_session": "ابدأ جلسة تعلّم تكيفيّة لمساقك.",
    "adaptive.comprehension_check": "فهم الاستيعاب",
    "adaptive.submit_answer": "إرسال الإجابة",
    "adaptive.skip": "تخطّي",
    "adaptive.try_another": "جرب سؤالاً آخر",
    "adaptive.continue": "متابعة",
    "adaptive.exit_loop": "خروج من الدورة",
    "adaptive.close": "إغلاق",
    "adaptive.diagnosis": "التشخيص",
    "adaptive.correct": "صحيح",
    "adaptive.partially_correct": "صحيح جزئياً",
    "adaptive.incorrect": "غير صحيح",
    "adaptive.adapted_explanation": "الشرح المعدل",
    "adaptive.session_complete": "اكتملت الجلسة.",
    "adaptive.session_complete_desc":
      "تم تسجيل أدلة تعلّمك. تم تحديث الإتقان من خلال نتائج التقييم المدققة فقط.",
    "adaptive.sources": "المصادر",
    "adaptive.error": "فشل تحميل السؤال.",
    "adaptive.answer_label": "إجابتك",
    "adaptive.answer_placeholder": "اكتب إجابتك…",
    "adaptive.retry_error": "فشل إرسال الإجابة.",
  },
};

export function useTranslation(languageOverride?: Language): Translations {
  const language = languageOverride ?? getStoredLanguage();
  const isRTL = language === "ar";

  const setLanguage = (next: Language) => {
    setStoredLanguage(next);
  };

  const t = (key: string, params?: Record<string, string | number>): string => {
    let text = dictionary[language][key] ?? dictionary["en"][key] ?? key;
    if (params) {
      text = text.replace(/\{\{(\w+)\}\}/g, (_match, name) => {
        const value = params[name];
        return value !== undefined ? String(value) : `{${name}}`;
      });
    }
    return text;
  };

  return { language, setLanguage, t, isRTL };
}
