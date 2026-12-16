# Terminator City　月面・明暗境界の街

黒い空に地球が浮かぶ月面都市を歩く、Windows PC 版 VRChat 向けのワールドです。展望回廊の窓からは6輪の保守車が見えます。車道の奥では通信アンテナが向きを変え、居住棟では二重扉のエアロックが試料を受け渡します。

![展望回廊から見た保守車と通信局。Blender Cycles で描画した作品画像](Cycles/TC_01.png)

## データの入手と使い方

**[制作データ一式をダウンロード](https://github.com/Xenoah/vrcworld-terminator-city/archive/refs/heads/main.zip)**　GitHub の **Code → Download ZIP** と同じ内容です。すべて展開してフォルダー内の `START.html` を開いてください。Git で取得する場合も同じ配置です。

| 目的 | 開くもの |
| --- | --- |
| 作品を歩く | 展開したフォルダーの `START.html` から WebGL 2 用の歩行版を開きます。ドラッグで視線を変え、WASD で歩き、T でツアーを再生します。 |
| 映像と全周画像を見る | `Preview/TerminatorCity_Tour.mp4` は54秒の無音ツアーです。`Preview/Observatory360.html` では展望回廊を見回せます。 |
| Blender で編集する | [Blender/TerminatorCity.blend](Blender/TerminatorCity.blend) を Blender 4.3.2 で開きます。画像11枚を内蔵し、1単位は1mです。Space で100秒のループを再生します。自動スクリプト実行は不要です。 |
| 別の3Dソフトで開く | [Exchange/TerminatorCity.glb](Exchange/TerminatorCity.glb) に形状・材質・アニメーションをまとめています。 |
| 生成工程をたどる | [Source/src](Source/src) に造形、ベイク、Unity・GLB 書き出し、ブラウザー版のコードがあります。詳しい環境と手順は[詳細ガイド](README.ja.md) を参照してください。 |

[詳細ガイド](README.ja.md) に各操作と再生成手順があります。ブラウザーでローカル HTML を開けない場合は、展開フォルダー内で `python -m http.server 8765 --bind 127.0.0.1` を実行し、同じ PC から [見学マップ](http://127.0.0.1:8765/START.html) にアクセスします。終了は Ctrl+C です。

整合性を確認する場合は、[SHA256SUMS.txt](SHA256SUMS.txt) がある場所で `sha256sum -c SHA256SUMS.txt` を実行できます。Python 3 では `python Source/tests/archive.py ../vrcworld-terminator-city-main.zip` で ZIP 自体のハッシュ、各ファイル、リンク、Unity パッケージ内のアセットと展開版の一致を確認できます。末尾は取得した ZIP のパスを指定してください。

## Unity で開く

1. Windows で [VRChat Creator Companion](https://vcc.docs.vrchat.com/) を使い、新しい **World** プロジェクトを作成します。制作時の対象は [Unity 2022.3.22f1](https://creators.vrchat.com/sdk/upgrade/current-unity-version/)、Built-in Render Pipeline、VRChat SDK Base と Worlds 3.10.7 です。
2. Unity の **Assets → Import Package → Custom Package** から [TerminatorCity.unitypackage](TerminatorCity.unitypackage) を選び、全項目を読み込みます。手動導入を選ぶ場合は Unity を閉じ、[Assets](Assets) 内の `TerminatorCity` フォルダーと `TerminatorCity.meta` を新規プロジェクトの Assets へコピーします。導入はどちらか一方で行います。
3. [Assets/TerminatorCity/TerminatorCity.unity](Assets/TerminatorCity/TerminatorCity.unity) を単独で開きます。VRC Scene Descriptor、スポーン、参照カメラを確認してください。Blueprint ID は空です。
4. [SDK と ClientSim の検査手順](SDK-checks.ja.md) に沿ってローカルで動作を確認します。[Editor 検査メニュー](OptionalEditor/README.ja.md) も任意で使えます。

![街の俯瞰。Blender Cycles で描画した作品画像](Cycles/TC_23.png)

## 動きと検証範囲

- 保守車の走行、6輪と点検アーム、通信アンテナ、試料搬送機、栽培室の表示・照明などを7組の Animator、23個の可動 Transform で動かします。各クライアントが個別に再生します。真空の屋外に風や伝搬音の演出はありません。
- Unity 用のデータは675,596三角形、137描画メッシュ、110個の BoxCollider を含みます。歩ける範囲は半径29cm・高さ1.85mの移動モデルで約1,097㎡です。
- [Blender でのアニメーション照合](Checks/master-check.json)、[Unity ファイルの静的検査](Checks/native-check.json)、[独立した PhysX の歩行試験](Checks/physx-check.json)、[ブラウザー版の移動試験](Checks/keyboard-route-check.json)、[外部ツールでのシェーダー検査](HLSL-checks.ja.md) を行いました。
- **未確認**　Unity Editor へのインポート、ClientSim、SDK Build & Test、Windows・VRChat クライアント・HMD 実機での再生とフレームレート。VRChat へのアップロードは行っていません。

## 制作と権利表記

月の地形と地球の雲・大陸は [terrain.py](Source/src/terrain.py) と [surfaces.py](Source/src/surfaces.py) による創作です。建築、機器、車両、表示、材質をこの作品用に生成し、[Blender の造形スクリプト](Source/src/blender_author.py) で編集可能な原本にしています。撮影画像は本作の Blender シーン、ツアーは本作のブラウザー版から作成しました。制作に生成 AI を利用しています。[VRChat の AI 利用申告](https://creators.vrchat.com/worlds/ai-usage-disclosure/) も参照してください。

| 使用箇所 | 出典と条件 |
| --- | --- |
| 歩行版の描画 | [Three.js r180](https://github.com/mrdoob/three.js/blob/r180/LICENSE) © 2010–2025 three.js authors、[MIT ライセンス全文](Licenses/Three.txt) |
| 表示用の字形アトラス | [DejaVu Sans Mono Bold](https://dejavu-fonts.github.io/)、Bitstream Vera の許諾条件とパブリックドメインの DejaVu 変更部分。[権利表記と条件全文](Licenses/DejaVu.txt) |
| 立体案内文字 | Blender 標準の Bfont を使って生成。フォントファイルの再配布はありません。 |

上記の許諾は各該当部分に適用されます。作品全体について新たなオープンソースライセンスは設定していません。Unity 本体、VRChat SDK、制作ツール本体は各公式配布元から入手してください。
