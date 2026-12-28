/**
 * 開示請求の資料を受け取る Google フォームを作る。
 * https://script.google.com で「新しいプロジェクト」を作り、この中身を貼って「実行」を押す。
 * 実行ログに出る2つのURLのうち「回答用」を data/manual/shiryo_form.json の url に入れる。
 * ファイルを送る欄はプログラムからは作れないので、できたフォームで「質問を追加」→「ファイルのアップロード」を1つ足す。
 */
function makeForm() {
  const f = FormApp.create('ぜいきんのゆくえ: 開示請求で受け取った資料を送る');
  f.setDescription('受け取った資料を運営者に送るフォームです。中身を確かめてから、サイトで公開します。あなたの名前や住所は、資料から消してください。回答は運営者だけが見ます。');
  const text = (title, help) => f.addTextItem().setTitle(title).setHelpText(help || '').setRequired(true);
  const long = (title, help, need) => f.addParagraphTextItem().setTitle(title).setHelpText(help || '').setRequired(need !== false);
  text('請求した先', '例: ○○市長、○○県議会議長');
  text('文書の件名(何の資料か)');
  long('請求した文', 'あなたの名前や住所は消してください。');
  f.addDateItem().setTitle('請求した日').setRequired(true);
  f.addDateItem().setTitle('決定の日').setRequired(true);
  f.addMultipleChoiceItem().setTitle('決定').setChoiceValues(['全部見られた', '一部が黒塗り', '見られなかった', '文書がなかった']).setRequired(true);
  long('黒塗りや見せない理由', '決定の紙に書いてあるとおりに', false);
  long('文書から分かったこと');
  text('サイトに出す呼び名', '出さなくてよければ「なし」');
  f.addCheckboxItem().setTitle('確かめたこと(全部にチェック)').setChoiceValues([
    '自分で開示請求して受け取った資料です',
    '個人の住所・電話番号・口座・印鑑の跡などは消しました',
    '黒塗りの下を読もうとしたり、はがしたりしていません',
    'この内容をサイトで公開してかまいません(自分で書いた説明は CC BY 4.0)',
  ]).setRequired(true).setValidation(FormApp.createCheckboxValidation().requireSelectExactly(4).build());
  Logger.log('回答用: ' + f.getPublishedUrl());
  Logger.log('編集用: ' + f.getEditUrl());
}
