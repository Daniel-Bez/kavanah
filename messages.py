"""Message pairs for the messaging generator.

Each entry is keyed by recipient kind and holds (spoken variants, sent text):
- spoken: reported-speech variants as they follow the ש connector in the prompt
  (the ש itself is added by the template). Mixing 3rd and 2nd person after ש
  ("תתקשר" / "תתקשרי") is common in speech.
- sent: what the recipient actually reads, i.e. the rewritten message.

Speaker gender is separate from recipient kind (אני אוהב vs אני אוהבת), so both
variants exist as separate entries. Hebrew forms reviewed by a native speaker.
"""

NEUTRAL_MESSAGES = [
    ("אני מאחר", "אני מאחר"),
    ("אני מאחרת", "אני מאחרת"),
    ("אני בדרך", "אני בדרך"),
    ("אני מגיע ב-10", "אני מגיע ב-10"),
    ("אני מגיעה בעשר וחצי", "אני מגיעה בעשר וחצי"),
    ("הפגישה בוטלה", "הפגישה בוטלה"),
    ("יש חלב במקרר", "יש חלב במקרר"),
    ("דני התקשר אליי", "דני התקשר אליי"),
    ("הזמנתי כבר בוואצאפ", "הזמנתי כבר בוואצאפ"),
    ("אני כבר בכביש 6", "אני כבר בכביש 6"),
    ("הכל סבבה", "הכל סבבה"),
]

REWRITE_MESSAGES = [
    {
        "male": (["יביא חלב"], "תביא חלב"),
        "female": (["תביא חלב"], "תביאי חלב"),
        "plural": (["יביאו חלב"], "תביאו חלב"),
    },
    {
        "male": (["הוא יכול לבוא"], "אתה יכול לבוא"),
        "female": (["היא יכולה לבוא"], "את יכולה לבוא"),
        "plural": (["הם יכולים לבוא"], "אתם יכולים לבוא"),
    },
    {
        "male": (["יתקשר אליי"], "תתקשר אליי"),
        "female": (["תתקשר אליי", "תתקשרי אליי"], "תתקשרי אליי"),
        "plural": (["יתקשרו אליי"], "תתקשרו אליי"),
    },
    {
        # Male speaker: אוהב
        "male": (["אני אוהב אותו"], "אני אוהב אותך"),
        "female": (["אני אוהב אותה"], "אני אוהב אותך"),
        "plural": (["אני אוהב אותם"], "אני אוהב אתכם"),
    },
    {
        # Female speaker: אוהבת
        "male": (["אני אוהבת אותו"], "אני אוהבת אותך"),
        "female": (["אני אוהבת אותה"], "אני אוהבת אותך"),
        "plural": (["אני אוהבת אותם"], "אני אוהבת אתכם"),
    },
    {

        "male": (["יעביר לי את המצגת", "תעביר לי את המצגת"], "תעביר לי את המצגת"),
        "female": (["תעביר לי את המצגת", "תעבירי לי את המצגת"], "תעבירי לי את המצגת"),
        "plural": (["יעבירו לי את המצגת", "תעבירו לי את המצגת"], "תעבירו לי את המצגת"),
    },
]
