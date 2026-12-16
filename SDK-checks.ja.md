# TerminatorCity の VRChat 接続チェック

対象は Windows PC 用、Unity 2022.3.22f1 の Built-in Render Pipeline。VRChat の[推奨バージョン](https://creators.vrchat.com/sdk/upgrade/current-unity-version/)と[導入手順](https://creators.vrchat.com/sdk/)を参照した。

## 新しい検証用プロジェクトで開く

1. VRChat Creator Companion で **Create New Project → World project** を選択し、空の保存先に作成する。既存ワールドとは別の場所を使う。検査対象の SDK は Worlds と Base の 3.10.7。SDK 自体は同梱しない。
2. 新規プロジェクトで **Assets → Import Package → Custom Package** から配布物の TerminatorCity.unitypackage を選び、全項目を読み込む。手動で導入する場合はこのパッケージを読み込まず、Unity を閉じてから配布物の Assets 内にある作品フォルダーと付随する .meta を、新規プロジェクトの Assets 内にコピーする。VCC の Packages と ProjectSettings はそのまま残す。
3. VCC から開き、Unity のコンパイルが終わったら本作の .unity シーン単独で開く。Windows Standalone x86_64 を確認する。SDK 読み込みの失敗や Missing Script があれば保存を避け、VCC で Worlds を復旧して開き直す。追加シーンとして読み込むと既定シーンのワールド定義が残る。
4. VRC Scene Descriptor と Pipeline Manager がシーン中にそれぞれ1つ、同じ有効オブジェクト上にあることを確認する。Blueprint ID は空欄のままでよい。Spawns の各要素には床のすぐ上に置いた Transform、Reference Camera には Camera を持つ専用 GameObject を指定する。参照カメラ配下にワールド本体を置かない。ClientSim がカメラの設定を取り込んだ後、そのオブジェクトを無効にするため。
5. [ClientSim](https://creators.vrchat.com/worlds/clientsim/) で再生し、初期視線、床、出入口、窓、手すり、表示の見え方、ローバーの折り返し、アンテナ、再スポーンを順に確認する。天体や遠景が欠けたら参照カメラの far clip plane と空の描画方式を確認する。
6. **VRChat SDK → Show Control Panel → Builder** でレイヤーと衝突マトリクスを含む警告を確認する。ローカル検証は [Build & Test Your World](https://creators.vrchat.com/worlds/creating-your-first-world/) を使う。Clients を 0 にするとビルドのみ、1 にするとクライアント1台で起動する。HMD テストでは Force Non-VR を外し、左右眼、頭の移動、出入口と窓際の当たり判定、フレーム時間を確認する。この手順にアップロードや公開は含まれない。

将来アップロードする場合、コード・シェーダー、プロシージャルモデル・視覚素材、制作ツール・検査に生成 AI を使用しているため、[AI Usage Disclosure](https://creators.vrchat.com/worlds/ai-usage-disclosure/) の AI Assets、AI Code、Other AI を参照する。

## 確認できた範囲

[公式VPM一覧](https://vrchat.github.io/packages/index.json) から取得した [SDK 3.10.7](https://github.com/vrchat/packages/releases/tag/3.10.7) の ZIP 2点を配布元の SHA-256 と照合。以下の値は SDK 付属の VRCDefaultWorldScene.unity と VRCWorld.prefab の両方で一致し、各プラグインの .meta でも GUID が一致した。

| 公式コンポーネント | fileID | GUID |
|---|---:|---|
| [VRC.SDK3.Components.VRCSceneDescriptor](https://creators.vrchat.com/worlds/components/vrc_scenedescriptor/) | -17141911 | 661092b4961be7145bfbe56e1e62337b |
| [VRC.Core.PipelineManager](https://creators.vrchat.com/sdk/vrcpipelinemanager/) | -1427037861 | 4ecd63eff847044b68db9453ce219299 |

SDK 接続用の YAML 断片を既定シーンへメモリ上で組み込み、両コンポーネント、スポーン、参照カメラのローカル参照を検証した。照合器はカメラの型違い、管理コンポーネント欠落、ID 重複、スポーンの型違い、既存 ID の付着、スポーン位置以上の高さに設定したリスポーン面、誤 GUID の7種類の異常サンプルを検出した。[配布シーンでの再検査](Checks/sdk-negative-check.json) はメモリ上で変更したテスト用入力を用い、ファイルに変更を加えない。これはファイル構造の静的確認であり、Unity の読み込み、C# コンパイル、ClientSim、SDK ビルドや VR 実機の試験は別途必要となる。

## コンポーネントと画像設定

[SDK 許可リストとの照合](Checks/sdk-asset-check.json) では、配布シーンにある9種、計692個のコンポーネントについて、SDK 3.10.7 の WorldValidation.cs に該当する型があることを確認した。参照カメラの子は0個。Animator 配下の子オブジェクト66件は、各制御対象内でパスとそのハッシュが一意だった。材質参照用の UV0.z は全1,048,017頂点で16ビット浮動小数点に変換しても値が一致した。

11枚の画像は縮小時に Box フィルターでミップマップを生成する設定。SDK の Builder に Kaiser フィルターを勧める情報が表示される可能性がある。公式コードの分類は Information で、切り替えは任意。再検査する場合は SDK の Base と Worlds の公式 ZIP を用意し、Source から `python tests/sdk_asset_review.py ../Assets/TerminatorCity BASE.zip WORLDS.zip` を実行する。いずれの ZIP も SDK 3.10.7 の配布元ハッシュと一致する必要がある。
