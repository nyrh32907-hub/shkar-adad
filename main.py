# -*- coding: utf-8 -*-
import os
import random
import unicodedata
import re

from kivy.app import App
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle

FONT_CANDIDATES = [
    "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
    "/system/fonts/NotoNaskhArabic-Regular.ttf",
    "/system/fonts/NotoSansArabic-Regular.ttf",
    "/system/fonts/DroidNaskh-Regular.ttf",
]

FONT_PATH = next(
    (p for p in FONT_CANDIDATES if os.path.exists(p)),
    None
)

if FONT_PATH:
    LabelBase.register(name="PersianFont", fn_regular=FONT_PATH)
    FONT = "PersianFont"
else:
    FONT = "Roboto"

FORMS = {}

for code in list(range(0xFB50, 0xFE00)) + list(range(0xFE70, 0xFF00)):
    presentation = chr(code)
    dec = unicodedata.decomposition(presentation)

    if not dec:
        continue

    parts = dec.split()
    tag = parts[0]

    if tag not in ("<isolated>", "<final>", "<initial>", "<medial>"):
        continue

    base = chr(int(parts[1], 16))
    forms = FORMS.setdefault(base, [None, None, None, None])

    index = {
        "<isolated>": 0,
        "<final>": 1,
        "<initial>": 2,
        "<medial>": 3
    }[tag]

    forms[index] = presentation


def joins_left(ch):
    f = FORMS.get(ch)
    return bool(f and (f[2] or f[3]))


def joins_right(ch):
    f = FORMS.get(ch)
    return bool(f and (f[1] or f[3]))


def shape_arabic(text):
    chars = list(text)
    out = []

    for i, ch in enumerate(chars):
        if ch not in FORMS:
            out.append(ch)
            continue

        prev = chars[i-1] if i > 0 else ""
        nxt = chars[i+1] if i+1 < len(chars) else ""

        connect_prev = (
            prev in FORMS and joins_left(prev) and joins_right(ch)
        )
        connect_next = (
            nxt in FORMS and joins_left(ch) and joins_right(nxt)
        )

        forms = FORMS[ch]

        if connect_prev and connect_next and forms[3]:
            out.append(forms[3])
        elif connect_prev and forms[1]:
            out.append(forms[1])
        elif connect_next and forms[2]:
            out.append(forms[2])
        elif forms[0]:
            out.append(forms[0])
        else:
            out.append(ch)

    return "".join(out)


def rtl(text):
    text = shape_arabic(str(text))
    tokens = re.findall(
        r'[A-Za-z0-9٠-٩۰-۹]+(?:[./:+-][A-Za-z0-9٠-٩۰-۹]+)*|.',
        text
    )
    tokens.reverse()
    return "".join(tokens)


def fa(text):
    return rtl(text)


QUESTIONS = [
    ("۳/۴", "گویا"),
    ("√۲", "گنگ"),
    ("۰/۲۵", "گویا"),
    ("π", "گنگ"),
    ("√۹", "گویا"),
    ("۱/۳", "گویا"),
    ("√۵", "گنگ"),
    ("۷", "گویا"),
    ("۰/۱۲۱۲۱۲…", "گنگ"),
    ("√۱۶", "گویا"),
    ("۲/۵", "گویا"),
    ("√۷", "گنگ"),
    ("۰", "گویا"),
    ("π + ۱", "گنگ"),
    ("۰/۷۵", "گویا"),
    ("√۳", "گنگ"),
]


class GameLabel(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)


class GameButton(Button):
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT)
        kwargs.setdefault("halign", "center")
        super().__init__(**kwargs)


class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(18)
        self.spacing = dp(12)

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self.bg = RoundedRectangle(radius=[dp(22)])

        self.bind(pos=self.update_bg, size=self.update_bg)

    def update_bg(self, *_):
        self.bg.pos = self.pos
        self.bg.size = self.size


class NumberGame(App):

    def build(self):
        Window.clearcolor = (.055, .09, .18, 1)

        self.score = 0
        self.number = 0
        self.answered = False

        self.questions = QUESTIONS[:]
        random.shuffle(self.questions)

        root = BoxLayout(
            orientation="vertical",
            padding=[dp(18), dp(12), dp(18), dp(12)],
            spacing=dp(8)
        )

        # مشخصات مدرسه و سازندگان

        root.add_widget(GameLabel(
            text=fa(
                "مدرسه: چهارده معصوم\n\n"
                "دبیر: صفوی\n\n"
                "تهیه کننده: زهرا نخعی\n\n"
                "همکار: نازنین فاطمه"
            ),
            font_size="16sp",
            color=(.95, .95, 1, 1),
            size_hint_y=None,
            height=dp(145)
        ))

        root.add_widget(GameLabel(
            text=fa("شکارچی اعداد"),
            font_size="30sp",
            bold=True,
            color=(1, .82, .30, 1),
            size_hint_y=None,
            height=dp(48)
        ))

        root.add_widget(GameLabel(
            text=fa("بازی اعداد گویا و گنگ"),
            font_size="17sp",
            color=(.78, .85, .96, 1),
            size_hint_y=None,
            height=dp(28)
        ))

        self.score_label = GameLabel(
            text="",
            font_size="18sp",
            bold=True,
            color=(.45, .9, .72, 1),
            size_hint_y=None,
            height=dp(34)
        )

        root.add_widget(self.score_label)
        root.add_widget(Widget(size_hint_y=.08))

        card = Card(size_hint_y=None, height=dp(200))

        card.add_widget(GameLabel(
            text=fa("این عدد چه نوعی است؟"),
            font_size="18sp",
            color=(.20, .27, .38, 1),
            size_hint_y=None,
            height=dp(42)
        ))

        self.question_label = GameLabel(
            text="",
            font_size="38sp",
            bold=True,
            color=(.12, .22, .38, 1),
            size_hint_y=None,
            height=dp(75)
        )

        card.add_widget(self.question_label)
        root.add_widget(card)

        buttons = BoxLayout(
            size_hint_y=None,
            height=dp(62),
            spacing=dp(12)
        )

        self.gang_btn = GameButton(
            text=fa("گنگ"),
            font_size="22sp",
            bold=True,
            background_normal="",
            background_color=(.35, .43, .82, 1),
            color=(1, 1, 1, 1)
        )

        self.goya_btn = GameButton(
            text=fa("گویا"),
            font_size="22sp",
            bold=True,
            background_normal="",
            background_color=(.10, .62, .48, 1),
            color=(1, 1, 1, 1)
        )

        self.goya_btn.bind(
            on_release=lambda *_: self.answer("گویا")
        )

        self.gang_btn.bind(
            on_release=lambda *_: self.answer("گنگ")
        )

        buttons.add_widget(self.gang_btn)
        buttons.add_widget(self.goya_btn)
        root.add_widget(buttons)

        self.feedback = GameLabel(
            text=fa("یکی از گزینه ها را انتخاب کن!"),
            font_size="16sp",
            color=(.88, .91, .97, 1),
            size_hint_y=None,
            height=dp(42)
        )

        root.add_widget(self.feedback)

        self.next_btn = GameButton(
            text=fa("سؤال بعدی"),
            font_size="18sp",
            bold=True,
            size_hint_y=None,
            height=dp(52),
            background_normal="",
            background_color=(.95, .62, .20, 1),
            color=(.12, .15, .22, 1),
            disabled=True
        )

        self.next_btn.bind(on_release=self.next_question)
        root.add_widget(self.next_btn)

        self.restart_btn = GameButton(
            text=fa("شروع دوباره"),
            font_size="15sp",
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=(.20, .27, .40, 1),
            color=(1, 1, 1, 1)
        )

        self.restart_btn.bind(on_release=self.restart)
        root.add_widget(self.restart_btn)

        self.show_question()

        return root

    def show_question(self):
        if self.number >= 10:
            self.question_label.text = fa("آفرین!")

            self.feedback.text = fa(
                "بازی تمام شد! امتیاز تو: {} از ۱۰".format(
                    self.score
                )
            )

            self.goya_btn.disabled = True
            self.gang_btn.disabled = True
            self.next_btn.disabled = True
            return

        self.current = self.questions[self.number]

        self.question_label.text = self.current[0]

        self.score_label.text = fa(
            "امتیاز: {} از ۱۰     سؤال: {}".format(
                self.score,
                self.number + 1
            )
        )

        self.feedback.text = fa("به نظرت گویاست یا گنگ؟")
        self.feedback.color = (.88, .91, .97, 1)

        self.answered = False

        self.goya_btn.disabled = False
        self.gang_btn.disabled = False
        self.next_btn.disabled = True

    def answer(self, choice):
        if self.answered:
            return

        self.answered = True

        if choice == self.current[1]:
            self.score += 1

            self.feedback.text = fa("آفرین! پاسخ درست بود")
            self.feedback.color = (.25, .9, .62, 1)

        else:
            self.feedback.text = fa(
                "پاسخ درست: " + self.current[1]
            )
            self.feedback.color = (1, .55, .48, 1)

        self.score_label.text = fa(
            "امتیاز: {} از ۱۰     سؤال: {}".format(
                self.score,
                self.number + 1
            )
        )

        self.goya_btn.disabled = True
        self.gang_btn.disabled = True
        self.next_btn.disabled = False

    def next_question(self, *_):
        if self.answered:
            self.number += 1
            self.show_question()

    def restart(self, *_):
        self.score = 0
        self.number = 0

        random.shuffle(self.questions)
        self.show_question()


if __name__ == "__main__":
    NumberGame().run()
