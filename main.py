"""
资金记录 App - 主程序
基于 Kivy 框架
"""
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleboxlayout import RecycleBoxLayout
from kivy.properties import NumericProperty, StringProperty
from database import Database


class MemberItem(BoxLayout):
    """成员列表项"""
    def __init__(self, member_data, on_select, on_delete, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = 50
        self.member_id = member_data['id']

        btn = Button(
            text=member_data['name'],
            size_hint_x=0.7
        )
        btn.bind(on_press=lambda x: on_select(self.member_id))

        del_btn = Button(
            text='删除',
            size_hint_x=0.3,
            background_color=(0.9, 0.3, 0.3, 1)
        )
        del_btn.bind(on_press=lambda x: on_delete(self.member_id))

        self.add_widget(btn)
        self.add_widget(del_btn)


class TransactionItem(BoxLayout):
    """交易记录项"""
    def __init__(self, trans_data, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = 60

        type_text = '存入' if trans_data['type'] == 'deposit' else '取出'
        color = (0.2, 0.7, 0.2, 1) if trans_data['type'] == 'deposit' else (0.9, 0.3, 0.3, 1)
        time_str = trans_data['timestamp'][:16].replace('T', ' ')

        info = f"{trans_data['member_name']} {type_text} {trans_data['amount']:.2f}"
        if trans_data['note']:
            info += f" ({trans_data['note']})"

        self.add_widget(Label(
            text=info,
            color=color,
            size_hint_x=0.8,
            halign='left',
            valign='middle'
        ))
        self.add_widget(Label(
            text=time_str,
            size_hint_x=0.2,
            font_size=12
        ))


class MainScreen(Screen):
    """主界面"""
    balance_text = StringProperty('总余额: 0.00')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = Database()
        self.selected_member_id = None
        self._build_ui()

    def _build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)

        # 顶部：总余额
        self.balance_label = Label(
            text=self.balance_text,
            font_size=28,
            size_hint_y=0.15,
            bold=True
        )
        layout.add_widget(self.balance_label)

        # 中部：成员列表
        self.member_list = BoxLayout(orientation='vertical', spacing=5)
        layout.add_widget(self.member_list)

        # 底部：操作按钮
        btn_layout = BoxLayout(size_hint_y=0.2, spacing=10)

        btn_layout.add_widget(Button(
            text='添加成员',
            on_press=self._show_add_member
        ))
        btn_layout.add_widget(Button(
            text='查看记录',
            on_press=lambda x: self._show_transactions()
        ))

        layout.add_widget(btn_layout)
        self.add_widget(layout)
        self._refresh()

    def _refresh(self):
        """刷新界面"""
        # 更新余额
        balance = self.db.get_total_balance()
        self.balance_label.text = f'总余额: {balance:.2f}'

        # 更新成员列表
        self.member_list.clear_widgets()
        members = self.db.get_members()
        if not members:
            self.member_list.add_widget(Label(text='暂无成员，请添加', color=(0.5, 0.5, 0.5, 1)))
        else:
            for member in members:
                self.member_list.add_widget(MemberItem(
                    member,
                    on_select=self._select_member,
                    on_delete=self._delete_member
                ))

    def _show_add_member(self, instance):
        """显示添加成员弹窗"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text='成员名称:', size_hint_y=0.3))
        name_input = TextInput(multiline=False, size_hint_y=0.3)
        content.add_widget(name_input)

        btn_layout = BoxLayout(size_hint_y=0.4, spacing=10)
        popup = Popup(title='添加成员', content=content, size_hint=(0.8, 0.4))

        def confirm(instance):
            name = name_input.text.strip()
            if name:
                if self.db.add_member(name):
                    self._refresh()
                    popup.dismiss()
                else:
                    self._show_msg('错误', '成员已存在')

        btn_layout.add_widget(Button(text='取消', on_press=popup.dismiss))
        btn_layout.add_widget(Button(text='确认', on_press=confirm))
        content.add_widget(btn_layout)

        popup.open()

    def _select_member(self, member_id):
        """选择成员进行操作"""
        self.selected_member_id = member_id
        self._show_member_actions()

    def _show_member_actions(self):
        """显示成员操作选项"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        popup = Popup(title='选择操作', content=content, size_hint=(0.8, 0.5))

        content.add_widget(Button(
            text='存入',
            background_color=(0.2, 0.7, 0.2, 1),
            on_press=lambda x: self._show_transaction_input('deposit', popup)
        ))
        content.add_widget(Button(
            text='取出',
            background_color=(0.9, 0.3, 0.3, 1),
            on_press=lambda x: self._show_transaction_input('withdraw', popup)
        ))
        content.add_widget(Button(
            text='查看此成员记录',
            on_press=lambda x: self._show_transactions(self.selected_member_id, popup)
        ))
        content.add_widget(Button(
            text='取消',
            on_press=popup.dismiss
        ))

        popup.open()

    def _show_transaction_input(self, trans_type, parent_popup):
        """显示交易输入弹窗"""
        parent_popup.dismiss()

        title = '存入金额' if trans_type == 'deposit' else '取出金额'
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        popup = Popup(title=title, content=content, size_hint=(0.8, 0.5))

        content.add_widget(Label(text='金额:', size_hint_y=0.25))
        amount_input = TextInput(
            input_filter='float',
            multiline=False,
            size_hint_y=0.25
        )
        content.add_widget(amount_input)

        content.add_widget(Label(text='备注(可选):', size_hint_y=0.25))
        note_input = TextInput(multiline=False, size_hint_y=0.25)
        content.add_widget(note_input)

        btn_layout = BoxLayout(size_hint_y=0.25, spacing=10)
        btn_layout.add_widget(Button(text='取消', on_press=popup.dismiss))
        btn_layout.add_widget(Button(
            text='确认',
            on_press=lambda x: self._do_transaction(
                trans_type, amount_input.text, note_input.text, popup
            )
        ))
        content.add_widget(btn_layout)

        popup.open()

    def _do_transaction(self, trans_type, amount_str, note, popup):
        """执行交易"""
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError()
            self.db.add_transaction(self.selected_member_id, trans_type, amount, note)
            self._refresh()
            popup.dismiss()
        except ValueError:
            self._show_msg('错误', '请输入有效金额')

    def _delete_member(self, member_id):
        """删除成员"""
        content = BoxLayout(orientation='vertical', padding=10)
        content.add_widget(Label(text='确定删除此成员及其所有记录？'))
        popup = Popup(title='确认删除', content=content, size_hint=(0.7, 0.3))

        btn_layout = BoxLayout(spacing=10)
        btn_layout.add_widget(Button(text='取消', on_press=popup.dismiss))
        btn_layout.add_widget(Button(
            text='删除',
            background_color=(0.9, 0.3, 0.3, 1),
            on_press=lambda x: self._confirm_delete(member_id, popup)
        ))
        content.add_widget(btn_layout)

        popup.open()

    def _confirm_delete(self, member_id, popup):
        """确认删除"""
        self.db.delete_member(member_id)
        popup.dismiss()
        self._refresh()

    def _show_transactions(self, member_id=None, parent_popup=None):
        """显示交易记录"""
        if parent_popup:
            parent_popup.dismiss()

        transactions = self.db.get_transactions(member_id)

        content = BoxLayout(orientation='vertical', padding=10, spacing=5)
        popup = Popup(
            title='交易记录' + (' - 全部' if not member_id else ''),
            content=content,
            size_hint=(0.9, 0.8)
        )

        if not transactions:
            content.add_widget(Label(text='暂无记录', color=(0.5, 0.5, 0.5, 1)))
        else:
            list_container = BoxLayout(orientation='vertical', spacing=5)
            for trans in transactions[:50]:  # 显示最近50条
                list_container.add_widget(TransactionItem(trans))

            scroll = BoxLayout()
            from kivy.uix.scrollview import ScrollView
            sv = ScrollView()
            sv.add_widget(list_container)
            content.add_widget(sv)

        content.add_widget(Button(
            text='关闭',
            size_hint_y=0.1,
            on_press=popup.dismiss
        ))

        popup.open()

    def _show_msg(self, title, msg):
        """显示消息弹窗"""
        content = BoxLayout(orientation='vertical', padding=10)
        content.add_widget(Label(text=msg))
        content.add_widget(Button(text='确定', size_hint_y=0.3, on_press=lambda x: popup.dismiss()))
        popup = Popup(title=title, content=content, size_hint=(0.7, 0.3))
        popup.open()


class MoneyTrackerApp(App):
    def build(self):
        self.title = '资金记录'
        return MainScreen()


if __name__ == '__main__':
    MoneyTrackerApp().run()