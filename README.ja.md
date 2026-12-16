# Terminator City　月面・明暗境界の街

ブラウザーでの体験、Unity への導入、Blender での再生成についての詳細ガイドです。公開版の配布情報と権利表記は [README](README.md) にあります。撮影番号 21〜26 や全周画像には、原本内の初期版より撮影位置の多い `Source/src/render_blender.py` を使ってください。

## 入口を選ぶ

- **順路を決める**　ZIP をフォルダーごと展開し、[START.html](START.html) を開きます。地図上の番号をクリックすると、歩行版の同じ番号の実画面を見られます。左右キーで推奨順に1周できます。歩行版へ移ると展望回廊から開始します。
- **動画で見る**　[54秒の無音ツアー](Preview/TerminatorCity_Tour.mp4) は、同梱の歩行版から撮影した H.264 動画です。11シーンを通してローバーの操縦席、試料搬送室、着陸船と都市の俯瞰も収録しました。
- **写真で見る**　[Blender の画像一覧](Cycles/index.html) で好きな撮影場所を選びます。画像を押すと PNG を原寸で開きます。
- **展望回廊の中を見渡す**　[全周ビューア](Preview/Observatory360.html) は Blender で描いた [4K 全周静止画](Cycles/TC_21_360.png) を内蔵しています。ドラッグか矢印キーで視線、ホイールかピンチで画角を変えられます。R で正面へ戻り、H で操作案内を切り替えます。見回せる単眼の静止画です。
- **歩いて見る**　展開した ZIP の [Preview/TerminatorCity.html](Preview/TerminatorCity.html) を WebGL 2 対応のデスクトップブラウザーで開きます。ドラッグで視線、WASD で歩行、左 Shift で早歩き、Space で機器を一時停止、H で操作案内を再表示できます。タッチ画面では左下のスティックで移動し、画面のスワイプで視線を変えられます。角括弧キーか右上の矢印で全13地点を巡れます。T か右上の ▶ で54秒の見学ツアーを再生します。T か Esc で開始前の徒歩位置に戻ります。数字キーは 1〜9 と 0 が地点 01〜10 に対応します。
- **Blender で編集する**　[Blender/TerminatorCity.blend](Blender/TerminatorCity.blend) を Blender 4.3.2 で開きます。最初のカメラは展望回廊から車道を向いています。Space で100秒のタイムラインを再生できます。テンキーの 0 でカメラ視点と自由視点を切り替えます。編集時はオーバーレイをオンにします。テクスチャは原本に格納しました。自動スクリプト実行は不要です。
- **VRChat 向けに開く**　Windows PC 版を対象に、[VRChat 公式推奨](https://creators.vrchat.com/sdk/upgrade/current-unity-version/)の Unity 2022.3.22f1 と Built-in Render Pipeline を使用します。VRChat Creator Companion の World テンプレートで新規プロジェクトを作成します。[Assets → Import Package → Custom Package](https://docs.unity3d.com/2022.3/Documentation/Manual/AssetPackagesImport.html) から `TerminatorCity.unitypackage` を選び、全項目を読み込みます。手動導入の場合は Unity を閉じて `Assets/TerminatorCity` と `Assets/TerminatorCity.meta` を両方とも新規プロジェクトの Assets 内へコピーします。どちらか一方で導入後、**Assets/TerminatorCity/TerminatorCity.unity** を単独で開きます。ローカル検証の流れは [SDK導入と検査](SDK-checks.ja.md) をご覧ください。
- **ほかの 3D ソフトに渡す**　[Exchange/TerminatorCity.glb](Exchange/TerminatorCity.glb) は PBR 形状と100秒のアニメーションをまとめた交換用です。[GLB の開き方](Exchange/GLB.ja.md)に付属カメラ、照明とループの違いを記載しました。

HTML は表示エンジンと素材を内蔵しています。ブラウザーがローカルファイルの表示を制限している場合は Preview フォルダーで `python -m http.server 8765 --bind 127.0.0.1` を実行し、[ローカル表示](http://127.0.0.1:8765/TerminatorCity.html)を開きます。終了は Ctrl+C です。

## 歩く順路

1. **展望回廊**　目の前を保守車 Kestrel 06 が横切ります。片道54m、最高1.5m/s、往復100秒です。約23秒と73秒に停車して点検アームを伸ばします。右の通信アンテナ DS-04 は直径8.94m、方位と仰角が48秒周期で変化します。回廊東端から外の連絡橋を歩くと、通信設備の側面を見渡せます。東の歩廊を南端まで回り込むと、太陽電池を開いた無人補給船 Ibis 12 が見えます。
2. **与圧通路と HAB 03**　出発位置から振り返り、天井灯と圧力表示をたどって居住棟へ。進行方向の右側が談話席とギャレー、向かい側が水耕栽培棚です。照明ユニットと生育グラフの走査線が動きます。人用の通路は常時開放で、座席は家具です。
3. **試料搬送室 E2**　居住棟から南へ進むと、東側の観覧窓越しに、左右の扉の間を動く月面試料の搬送台が見えます。手前の計器で圧力と搬送方向を確認できます。48秒で1往復し、左右の扉が同時に開かないように動きます。
4. **南デッキから調査区へ**　西側のスロープを下り、ロープ沿いに月面を進むと、直径約22mの衝突痕を間近で観察できます。車道や遠景の建物、クレーター内部への進入はできません。

地球の視直径は約1.9度です。地球の雲、大陸、月の地形は創作です。真空の屋外に空気遠近、風、排気煙、伝搬音は付けていません。プレイヤー移動は標準重力です。可動部は各クライアントで再生する7組の Animator に分け、23個の Transform を動かします。プレイヤー同士での時刻同期はありません。

### 地図を使う

[見学マップ](START.html) は Unity シーンの BoxCollider を読み戻し、半径29cmの歩行モデルが到達できる場所を青で、推奨順路を橙で表示しています。番号は歩行版の地点番号です。順路は 01 → 02 → 03 → 10 → 13 → 07 → 11 → 12 → 09 → 05 → 06 → 08 → 04 → 01 です。ガイドの左右キーはこの順、歩行版の矢印は番号順です。往復する道も含め約296mです。

- 東の展望台と南の調査区は行き止まりなので、同じ経路を戻ります。見学順に歩く場合、02・03の観察位置ではガラスから約40cm通路側に寄ると余裕があります。
- [地図上の経路](Checks/route-check.json) では水平25mm以下の間隔で11,819点の足元を検査しました。3体格とも、5cm格子で最も近い歩行判定はすべて通行可でした。距離には格子上の床高を補間しています。
- [歩行版の4周](Checks/keyboard-route-check.json) はブラウザー上でキーボード入力を模擬しました。通常歩行と早歩き、順路と逆回りで、計33,785回の移動・旋回処理を評価し、約1,183mを走破しました。画像描画のフレームレートを測る試験は含みません。
- [ガイド検査](Checks/guide-check.json) は幅320〜1,440pxの5条件、13地点の画像選択、左右キーと歩行版の起動を調べたものです。
- [順路上の体の幅と高さ](Checks/capsule-check.json) は、11,819点をつないだ全11,818区間で調べました。各区間を連続して動く直立カプセルを使い、床に接する下端25mmを除き、静止面614,328三角形と動く43メッシュの全周期の範囲を照合しました。半径29・35・45cm、高さ1.85・2.15・2.35mの3体格とも接触はありませんでした。順路上で可動部との間隔は少なくとも約1.32mです。通路全体の最も狭い場所の値は下の「歩ける場所と可動物の隙間」にあります。

### 物理エンジンでの独立歩行試験

[PhysX での歩行記録](Checks/physx-check.json) では、Unity 用シーンにある110個の BoxCollider を読み、独立した PhysX 5.12.0 の静止物体に変換しました。床上9cmのスポーン位置から重力で接地し、経路の座標を目標にカプセル型のキャラクターコントローラーを移動させました。途中で位置を直接セットする処理はありません。歩行中は床に沿うよう毎秒1.5m相当の下向き移動を加え、接触の余裕を2cm、段差を20cm、登れる傾斜の上限を45度としています。

3体格で正順と逆順を試しました。歩行速度と時間刻みの組は毎秒1.6m・90分の1秒、3.2m・72分の1秒、4m・60分の1秒です。合計18周、約5,323mの移動中、166,272回すべてで下方に接触があり、側面と頭上の衝突はありませんでした。別の試験で、回廊の窓台、東展望台、南デッキ、クレーター調査区の柵に向かって歩くと、3体格とも想定した衝突面の手前で停止しました。時間刻みは実測フレームレートを表しません。Unity・VRChat のキャラクター設定やジャンプを再現する試験ではありません。

再検査には [fabmax の PhysX バインディング](https://github.com/fabmax/physx-js-webidl) と Chromium を使います。配布物の Source から以下を実行します。外部の物理エンジンは配布物に同梱していません。

```sh
npm install --prefix working/physics --ignore-scripts --no-save physx-js-webidl@2.9.1
python tests/physx_cct.py ../Assets/TerminatorCity ../Checks/route-check.json
```

## 光と素材

太陽の照射方向を基準に、Blender から評価した静止面に光線を当て、4,096 × 4,096 の深度データを計算しました。日照と機器の影に加えて、各頂点の周囲遮蔽と照明を記録し、1回の拡散反射を96方向から近似しています。反射面には現地8か所で計算した6段階の粗さの環境マップを使用します。移動体は環境マップの撮影対象から外し、動きに追従するローバーの車内灯を車体側に焼き込みました。実時間のレイトレーシングは不要です。すべての反射や透過を正確に再現するものではありません。

Blender 原本では装甲・配管・断熱箔・織物・椅子の表皮などを独立した PBR 材質で編集できます。描画負荷を抑えるため、Unity とブラウザーでは、同種の質感を使用する面を機構・空間ごとにまとめています。頂点の UV0.z は Maps/palette.png の参照位置です。UV の第3成分、頂点カラーと寸法を維持してください。表面の色と光沢を個別に変更する際は原本の材質を調整して書き出します。

## 実寸と検証

1 Unity unit = 1m です。主扉の開口は幅3.0m、高さ2.65m、居住区の主通路は幅3.2mです。スポーンは床上9cmにあります。南デッキから月面調査区へは高低差2.6mのスロープで下ります。床、壁、窓、手すりと家具に箱形の当たり判定を置きました。

- [Blender 再読込](Checks/blender-check.json) と [Unity ファイル検査](Checks/unity-check.json) で形状、スポーンと可動部を確認しました。半径29cm、高さ1.85mの歩行モデルが到達できる面積は5cm格子の平面投影で約1,097㎡です。半径35cmと45cmも含め、3サイズで全19地点の連結を検査しました。
- [実形状との照合](Checks/clearance-check.json) では上記3体格で延べ1,262,661地点をサンプリングしました。歩行範囲の各格子点の中心で、足元から7.5cm上を起点に各体格の頭頂までの静止面、および足元より7.5cmを超えて低い床を調べた結果は各0件でした。円筒の全周、ジャンプ、任意サイズのアバターは試験範囲外です。
- [描画用メッシュ検査](Checks/runtime-check.json) で、結合前後の全三角形について、頂点位置・面順・法線・UV・照明値・材質番号の一致を確認しています。[パッケージ検査](Checks/unitypackage-check.json) では .unitypackage の各 GUID、パスと実データを Assets 版と照合しました。
- [Unity シーンの読み戻し](Checks/native-check.json) はファイルの値と参照、アニメーションの結合と継ぎ目を検査します。[シェーダー検査](HLSL-checks.ja.md)には対象バージョンの公式ヘッダーと外部コンパイラーを使用しました。
- [配布シーンからの独立描画](Checks/vulkan-check.json) は、Unity 用のメッシュ、材質、動作曲線、シェーダーを直接読み、Vulkan の CPU ドライバーで [画像](Checks/Vulkan) を出力しました。13地点と動作後の6場面で、両眼を一度に描いた38枚が片眼ずつ描いた同位置の画像と全画素の RGB 値で一致しました。[使用した条件と再実行手順](HLSL-checks.ja.md) をご参照ください。
- [WebGL 検証](Checks/webgl.json) と [Views](Views) は同じ形状を使ったブラウザー版の実測と画面です。検証環境のブラウザーは file URL を制限しているため、ローカル HTTP 配信とオフラインの HTML 読み込みで動作を確認しました。ブラウザーの照明・当たり判定は独自実装です。
- **未確認の範囲**　制作環境には Unity Editor と VRChat クライアントがありません。Unity インポート、ShaderLab コンパイル、ClientSim、SDK Build & Test、Windows PC・HMD 上での描画とフレーム時間は未確認です。VRChat へのアップロードや公開、既存プロジェクトやアカウントの変更は行っていません。

Unity で開いた後に検査したい場合は [任意の Editor 検査メニュー](OptionalEditor/README.ja.md) を使用できます。追加導入は任意です。標準パッケージに含まれるカスタム実行コードは描画シェーダーだけです。

### 歩ける場所と可動物の隙間

[可動域の検査](Checks/swept-volume-check.json) では、Unity 用の43メッシュの境界箱に対し、23機構の移動曲線を含む範囲と、回転で各頂点が描く円弧の極値を求めました。各階層の変化を独立に組み合わせて大きめの箱で包み、1秒を60分割した各時刻で計1,324,184点の隅が箱に入ることを確認しました。

これらの箱と3体格の歩行格子に立てた円柱を計54,294,423組照合した結果、重なりは0組でした。最も近い箇所の隙間は栽培室の生育グラフで少なくとも13.5mm、ローバーのアーム先端と歩廊を歩く円柱は少なくとも約1.04mです。格子間を含む全位置、アバターの手足、ジャンプ、Unity 上での曲線の再サンプリングは試験範囲外です。

### Blender での描画

[Blender の画像一覧](Cycles/index.html) には付属の .blend を読み戻し、Blender 5.3.1 の Cycles CPU で描いた参考画像を収録しました。全周画像はフレーム43、床上1.61mのカメラから24サンプル、正距円筒図法で4,096×2,048ピクセルです。設定と時間は [描画記録](Cycles/Cycles.json) にあります。ゲーム用のシェーダーや VRChat のプレイヤーカメラは使用していません。歩行版の見え方を確認する場合は [Views](Views) を開いてください。

[全周検査](Checks/projection-check.json) は4方位、上向き、拡大、初期位置への復帰、縦画面の8条件をオフラインで描画しました。画像から直接求めた色と画面上の色の相関係数は、いずれも0.99を超えました。

[画像一覧の検査](Checks/gallery-check.json) では3種類の画面幅で各項目に移動し、画像の読込、リンク先と原画像のハッシュを確認しました。

画像を追加するときは、描画コマンドの `--panorama` を外し、`--views 1,23` のように撮影位置を指定します。出力を `deliver/Proof` に保存した場合、`python src/album.py deliver/Proof` で画像一覧と記録を `deliver/Catalogue` に作れます。撮影位置1と21の出力が必要です。配布版ではこのフォルダー全体を `Cycles` として配置しています。

[動画と全周表示の起動検査](Checks/media-check.json) では、見学ガイドから全周表示に進み右へ45度回転できること、動画に切り替えて最初の1秒間を再生できることを確認しました。動画の全編検査は別途 FFmpeg で行いました。

### 奥行きの確認

[左右の画像](Checks/Stereo) はブラウザー版で左右32mmずつカメラをずらして撮影しました。合成したVR映像ではありません。両眼の間隔を64mmにしたときに、3D形状から予測する視差と、描画画像どうしの実測が合うかを比べるための資料です。識別できた対応点は計2,136点で、水平視差が予測値の1ピクセル以内だった割合は、居住区97.53%、与圧通路98.8%、東補給場100%でした。視差と機器の前後関係は [視差検査](Checks/stereo-check.json) に記録しています。静止した不透明面の距離を参照しており、動く部分・ガラス・文字は距離計算に含めていません。Unity の両眼描画や HMD の実測は別途必要です。

### 工程別の集計

Checks の機器別ファイルは設計レシピの単体試験です。例えば居住区は単体試験の設計形状で84,524三角形、Blender のモディファイアを評価した形状で83,572三角形です。全体では Blender で675,634三角形、書き出し時に面積がほぼゼロの38面を除いて675,596三角形です。Unity 用・GLB 版ともにこの面数で一致します。描画用に大きなメッシュを空間分割する際、境界の頂点を複製するため頂点数は変わります。

### カメラ、ローバーと光の測定

- [動画の検査](Checks/film-qc-check.json) は1,280×720、毎秒24フレームの動画を54秒間デコードしました。撮影時の1,296枚の PNG に重複はありません。場面の冒頭など計66枚について、元画像と再生画像の明るさを縦横8ピクセルおきに比較し、平均絶対差が最大のフレームでも255段階中2.003でした。
- [ツアー経路](Checks/tour-check.json) は 16:9・24fps の1,296フレームで、カメラから画面内45方向へ視線を飛ばした結果です。38組の機構・静止メッシュ群に対して移動と回転を適用し、約222万回照合しました。近面クリップ5cmを切ったサンプルは0件です。すべてのピクセルやユーザーによる任意の視点変更までは保証しません。
- [車輪と試料搬送の検査](Checks/mechanics-check.json) は、配布用の Unity メッシュと曲線を1秒120分割で読み取りました。6輪の最下点から地形までを計72,006回照合し、浮きは検出せず、沈み込みは地形面まで最大約3.4mm、轍の盛り上がりを含めて最大約10.4mmでした。車輪の回転量に合わせた周期運動で、走行中の地形変形やサスペンションの物理演算はありません。試料搬送室は48秒間の5,761時点を調べ、2扉の同時開放と、両扉を閉じたままの試料台の移動は各0回でした。
- [機構の読込試験](Checks/master-check.json) は Blender の依存グラフ上で各ピボットの動きを実際に評価し、書き出した時間軸と比較しています。23機構それぞれ6,050姿勢、計139,150回です。[操縦席](Checks/cockpit-check.json) と [着陸船](Checks/lander-check.json) には各モデルの単体試験も付けています。
- [拡散反射](Checks/scatter-check.json) は8,341万方向、[反射用画像](Checks/optics-check.json) は8地点合計406万方向のサンプルに基づきます。録画用 HTML の初期視点では、画面に描く本体パスの描画命令は84回でした。影用パス・両眼描画・アバターの負荷は含みません。

### 表示負荷の判断材料

[WebGL の描画回数](Checks/submission-check.json) は、全13地点で再生開始時の drawElements などの呼び出しを描画先ごとに計測したものです。1視点あたり本体18〜90回、影32回、合計50〜122回で中央値は102回です。影を含む投入三角形数の最大は575,135面でした。PC 版の Unity では影や両眼描画などの条件が異なります。

同じ記録に Unity 向けファイルのデータ量を集計しています。頂点とインデックスで計45,974,256バイト、画像を32bit RGBAの非圧縮形式でミップマップも含めて合算すると総計約137.3MiBです。プラットフォームごとの圧縮、追加の画像コピー、バッファ、アバター、Unity 自体の使用量は含まない試算です。

## Blender 原本からの再生成

[再生成試験](Checks/regeneration-check.json) では、付属の原本を再度開く経路と、空の Blender でレシピから作り直す経路を別々に実行しました。Assets 内の全365ファイルと Unity パッケージは両経路の結果が配布版とバイト単位で一致しました。レシピから再生成した GLB と歩行版 HTML も配布版と一致しました。再保存した .blend はセッション情報等でファイルのハッシュが変わるため、評価後の形状やアニメーションの値を比較しました。

[複製を編集した試験](Checks/editability-check.json) では、Blender で追加した面取り部品と、移動量を変えた生育グラフを保存し、再度開いて別の Unity パッケージに書き出しました。Unity 用データから読み戻した部品は108三角形、寸法は X・Y・Z 順に0.342・0.217・0.561m、色は sRGB (55, 182, 144)、金属度0.56、粗さ0.29でした。グラフの移動幅は1.083mから0.8664mへ変化しました。試験用の変更は配布用の街には含めていません。試す場合は次の環境を用意して Source から `python tests/edited_copy.py --master ../Blender/TerminatorCity.blend --output working/edit-test` を実行します。出力先には未作成のフォルダー名を指定します。

Unity に導入するだけならこの工程は不要です。Source 以下に再生成用コードを収録しました。Linux の Blender 4.3.2、Python 3.12、Node.js 24 で検証しています。Blender 内蔵 Python にも NumPy、SciPy、Pillow が必要です。展開した Source から開始します。

```sh
python -m pip install -r requirements.txt
npm install --cache working/npm-cache --prefix working --no-save three@0.180.0 esbuild@0.25.10
blender -b ../Blender/TerminatorCity.blend -t 3 --python-exit-code 1 --python src/blender_export.py
python src/build.py --shadow 4096 --ao 32
python src/scatter.py --samples 96
python src/optics.py --samples 2
python src/runtime.py
python src/unity.py
python src/unitypackage.py
python src/preview.py
python src/glb.py --blender
python tests/check_unity.py --compare
python tests/verify_sdk.py staging/Assets/TerminatorCity/TerminatorCity.unity
python tests/audit_native.py staging/Assets/TerminatorCity --buffers working
python tests/sdk_negative.py
python tests/clearance.py
python tests/swept_volume.py
python tests/capsule_route.py ../Assets/TerminatorCity ../Checks/route-check.json
python tests/mechanics.py
python src/route.py > working/route-check.json
python tests/route_walk.py
python tests/submissions.py
python tests/tour_camera.py
python tests/stereo.py
python tests/viewer_gate.py
python tests/capture.py --proof --width 800 --out working/tour-samples
```

変更した原本を使う場合は、上記の .blend のパスを置き換えてください。メッシュ・カーブ・文字・ライトは各エリアの親オブジェクト以下に配置し、既存の TC 材質スロットを使います。照明を追加する場合は tc_light 属性を持つ既存の LUX ライトを複製します。色は TC_Tint ノード、金属度と粗さは Principled BSDF にあります。COL で始まる非表示の Empty は衝突領域の寸法と位置です。可動部は専用ピボットと単軸の周期 F カーブを持ちます。変換時はピボットの名前、カスタムプロパティ、フレーム1の開始キーと終端の姿勢、左右で同じ接線のベジェハンドルを維持してください。Blender 固有の任意のノードやリグを変換する汎用ツールではありません。

`staging/Assets` に Unity データ、`deliver` に HTML、`working/glb` に交換用データを書き出します。右手系の Y 上座標に変換した後、Z の符号と面順を反転して Unity に渡します。再生成前に既存の staging を別名で保管すると不要な旧ファイルが残りません。ブラウザー検査には環境変数 CHROME、未指定時は /usr/bin/chromium を使います。

`src/route.py` は `deliver/START.html` を生成します。ガイドのリンクは配布 ZIP の階層を参照します。ガイドを検査するには展開した配布版の Source から `python tests/guide_gate.py ..` と `python tests/media_gate.py ..` を実行します。

見学ツアーを動画に書き出す場合は FFmpeg と ffprobe を用意し、`python tests/capture.py --width 1280 --fps 24 --video --out working/video` を実行してください。完成後に `python tests/film_qc.py working/video` で [録画](Checks/film-check.json) と [デコード検査](Checks/film-qc-check.json) の内容を再確認できます。カメラ経路・尺を変える場合は `src/traverse.json` を編集し、preview.py を再実行します。ブラウザー専用の見学ツアーは VRChat プレイヤーのカメラを操作しません。

### 全周画像の再描画

別のカメラ位置も使えます。カメラ名と撮影時刻は `src/render_blender.py` にあります。以下は Blender で同じ位置を描き、全周ビューアを生成する手順です。配布画像は Blender の bpy 5.3.1 モジュールを使いました。お使いの Blender がデノイズ非対応の場合は描画コマンドに `--raw` を追加します。

```sh
blender -b --factory-startup -t 2 --python-exit-code 1 --python src/render_blender.py -- --master ../Blender/TerminatorCity.blend --panorama --width 4096 --samples 24 --views 21 --out deliver/Proof --threads 2
python src/panorama.py
python tests/panorama_gate.py
```

### 造形レシピから新しい Blender 原本を作る

オリジナルの形状生成からやり直す場合だけ実行します。DejaVuSansMono-Bold.ttf をシステムフォント検索パスか作業ディレクトリに配置します。生成先の `working/TerminatorCity.blend` は上書きされるため、編集済みの原本は別の場所に保管してください。

```sh
python src/surfaces.py
blender -b --factory-startup -t 3 --python-exit-code 1 --python src/blender_author.py
blender -b working/TerminatorCity.blend -t 3 --python-exit-code 1 --python src/blender_export.py
```

以降は前節の build.py から進めます。機器単体の検査には `python src/rover.py`、`python src/quarters.py`、`python src/terrain.py`、`python src/viaduct.py` も使用できます。

すべての3D形状、地表、地球、機器表示、材質パターンは本作用の手続き生成です。表示用の字形アトラスには DejaVu Sans Mono Bold を使用し、ブラウザー版には Three.js r180 を同梱しています。帰属・再配布条件は [Licenses](Licenses) と HTML 末尾にあります。Unity と VRChat SDK は各配布元から導入してください。
