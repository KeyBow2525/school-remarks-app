import openpyxl
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse
from .forms import UploadFileForm
from .models import Attendance
import requests

# DifyのエンドポイントURLとAPIキー
DIFY_API_URL = "http://localhost/..."
DIFY_API_KEY = "DIFY_API_KEY"

def upload_file(request):
    if request.method == 'POST':
        form = UploadFileForm(request.POST, request.FILES)
        if form.is_valid():
            file = request.FILES['file']
            wb = openpyxl.load_workbook(file)
            sheet = wb.active

            # 既存のデータを削除して更新
            Attendance.objects.all().delete()

            # Excelの内容をデータベースに保存
            for row in sheet.iter_rows(min_row=2, values_only=True):
                number, remarks = row
                remarks = remarks or ''  # remarks が None の場合は空文字列に変換
                Attendance.objects.create(number=number, remarks=remarks)

            return redirect('attendance:list')

    else:
        form = UploadFileForm()

    attendances = Attendance.objects.all()
    return render(request, 'attendance/list.html', {'form': form, 'attendances': attendances})

def download_xlsx(request):
    attendances = Attendance.objects.all()

    # 新しいExcelファイルを作成
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['出席番号', '所見'])

    # データを追加
    for attendance in attendances:
        ws.append([attendance.number, attendance.remarks])

    # Excelファイルを応答として返す
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=attendance_list.xlsx'
    wb.save(response)
    return response

def edit_remarks(request, number):
    attendance = get_object_or_404(Attendance, number=number)
    
    initial_input = '''あなたは生徒に大きな期待を寄せている中学校の教師です。
以下の生徒に関する総合所見案を条件にしたがって作成してください。

# 生徒情報

## 生徒詳細
- 印象：

## 評定（5段階評価）
- 国語：
- 数字：
- 英語：
- 社会：
- 理科：

## 所属委員会
- 生徒会：
- 所属委員会：

## 部活・表彰
- 部活：
- 表彰：

# 条件

## 出力条件
- すべての内容を一つの文章にまとめて、200文字前後で出力すること
- 改行しないこと
- 文末には記述した内容を踏まえ、これから期待したいことを記載すること
- 評定については、実際の数値は記載しないこと

## 前提条件
- ポジティブな表現であること
- 敬語等、丁寧な言葉を使うこと

## 内容の割合の条件
- 「評定（5段階評価）」と「所属委員会」と「部活・表彰」について、の文章量の割合を1:3:1にすること'''

    render(request, 'attendance/edit.html', {
        'attendance': attendance,
        'initial_input': initial_input  # 初期入力をテンプレートに渡す
    })

    if request.method == 'POST':
        # ユーザーが入力したプロンプトを取得
        user_input = request.POST.get('user_input', '')

        if 'send_prompt' in request.POST:  # プロンプト送信ボタンが押された場合
            # Difyにプロンプトを送信して返答を取得
            if user_input:
                response = requests.post(
                    DIFY_API_URL,
                    json={
                        'inputs': {}, # プロンプトを送信
                        'query': user_input, 
                        'response_mode': 'blocking',
                        'user': 'xx@xx'  # 必須の 'user' 引数を追加
                    },
                    headers={'Authorization': f'Bearer {DIFY_API_KEY}'}
                )

                # 応答からメッセージを取得
                response_data = response.json()
                print(response_data)  # APIのレスポンスをコンソールに表示（デバッグ用）

                # LLMからの返答を取得
                llm_reply = response_data.get('answer', '')  # 'answer' フィールドから取得

                # 応答が正しく取得できているか確認
                print(f'LLM Reply: {llm_reply}')

                # LLMの返答を所見に設定
                attendance.remarks = llm_reply
                attendance.save()  # 応答をデータベースに保存

            # フォームを再度レンダリングしてLLMの返答を表示
            return render(request, 'attendance/edit.html', {'attendance': attendance})

        elif 'finish_edit' in request.POST:  # 編集完了ボタンが押された場合
            # 所見を保存してページ1にリダイレクト
            attendance.remarks = request.POST.get('remarks', attendance.remarks)  # 編集された所見を保存
            attendance.save()  # データベースに保存
            return redirect('attendance:list')  # ページ1にリダイレクト
        
        pass

    return render(request, 'attendance/edit.html', {
        'attendance': attendance,
        'initial_input': initial_input  # 初期入力をテンプレートに渡す
    })


