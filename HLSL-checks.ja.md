# LunarSurface のシェーダー検査

対象ファイルの SHA-256 と検査結果を[集計表](Checks/hlsl-check.json)に記載した。手元の版と比較する際は、対象の SHA-256 の一致を先に確認する。

## 検査範囲

- Unity 2022.3.22f1 の Built-in 用シェーダーヘッダーを使用し、`CGPROGRAM` の本文をそのまま抽出した。Unity が自動挿入する [HLSLSupport.cginc と UnityShaderVariables.cginc](https://docs.unity3d.com/2022.3/Documentation/Manual/SL-BuiltinIncludes.html) を冒頭に加えた。
- 通常描画は32条件。モノ・ステレオ、インスタンシングの有無、リニア・ガンマ、影の4条件を掛け合わせた。影の4条件は無効・スクリーン・ソフト指定・直接投影。影を作る処理は8条件。モノ・ステレオ、インスタンシングの有無、深度・キューブを切り替えた。
- 頂点処理とピクセル処理を別にコンパイルし、各コンパイラーにつき80件を確認した。Unity の D3D11 用マクロを選択し、glslang と spirv-val で SPIR-V、Microsoft DXC と dxv で Shader Model 6.0 の DXIL を検査した。条件によって同じコードが生成されることがある。
- 頂点出力とピクセル入力の型、ステレオ時の目の振り分け、通常描画での目別カメラ位置、スクリーン影のテクスチャ配列、表面の微分処理、日照計算用テクスチャの参照を確認した。[Unity のステレオ描画手順](https://docs.unity3d.com/2022.3/Documentation/Manual/SinglePassInstancing.html) も参照した。
- ShaderLab の解析、Unity 内部の全キーワード・バリアント選択、実際の Direct3D 11 用バイナリ、VRChat の SDK ビルド、GPU の描画と VR 実機での左右眼・影の品質は別途確認が必要。

## 再検査

展開後に Source ディレクトリへ移動してから次のコマンドを実行する。Python 3.10 以降、glslangValidator、spirv-val、spirv-dis、Unity 2022.3.22f1 の CGIncludes が必要。DXIL も検査する場合は dxc と dxv のあるフォルダーを指定する。ヘッダーやコンパイラーのバイナリは含めていない。

```text
python tests/check_hlsl.py src/LunarSurface.shader --includes PATH_TO_CGINCLUDES --bin PATH_TO_GLSLANG_AND_SPIRV_TOOLS --dxbin PATH_TO_DXC_AND_DXV
```

両コンパイラーを使うには実行可能ファイルのあるフォルダーを指定する。glslang と SPIR-V Tools が PATH にある場合は `--bin` を省略できる。`--dxbin` を省くと SPIR-V のみを検査する。検査用ファイルはカレントディレクトリ内の一時フォルダーに作り、実行後に削除する。

参照用の公式配布元は [Unity 2022.3.22f1](https://unity.com/releases/editor/whats-new/2022.3.22f1)、[Built-in shaders](https://download.unity3d.com/download_unity/887be4894c44/builtin_shaders-2022.3.22f1.zip)、[Debian glslang-tools](https://packages.debian.org/trixie/glslang-tools)、[Debian spirv-tools](https://packages.debian.org/trixie/spirv-tools)、[Microsoft DirectXShaderCompiler v1.10.2611](https://github.com/microsoft/DirectXShaderCompiler/releases/tag/v1.10.2611)。Unity の公式アーカイブの内側にある `build/BuiltinShaders/builtin_shaders.zip` を展開し、`CGIncludes` を指定する方法でも再検査できる。

## Unity 用データを使った独立描画

[描画記録](Checks/vulkan-check.json) と [抜粋した画像](Checks/Vulkan) は、配布用の Unity シーンとシェーダーを直接読み、Linux のソフトウェア描画環境 Mesa llvmpipe で生成した。Unity Editor や VRChat のスクリーンショットではない。

1. シーンの階層と初期姿勢、アニメーションのキーと接線、137メッシュの頂点とインデックス、13材質の設定、画像とインポート設定を読み込んだ。座標・面順・法線は Unity 用の値をそのまま使った。
2. LunarSurface.shader の最初の CGPROGRAM を取り出し、上記の公式ヘッダーと組み合わせて glslang でコンパイルした。単眼と STEREO_INSTANCING_ON の2条件で、SPIR-V 検査を通過した頂点処理とピクセル処理を Vulkan で実行した。
3. 13地点を単眼で1,600×900ピクセルに描画し、同じ時刻・視点の [歩行版](Views) と比較した。各画素を Pillow の L モードで明るさに変換したとき、相関係数は0.9573〜0.9913。静止面の日照マップは有効で、動く物が落とす新しい影、縮小用ミップマップ、圧縮、マルチサンプルのアンチエイリアスは使っていない。
4. 同じ13地点と、別の時刻を選んだ6場面で、左右のカメラを各32mmずらして1,024×576ピクセルに描画した。両眼を一度に描く処理は各メッシュのインスタンス数を2とし、頂点側の Layer 出力により画像の2層に振り分けている。各層を片眼ずつ描いた同位置の画像と比較すると38枚とも全画素の RGB が一致した。逆の目と比較した平均絶対差は255段階中、最小でも9.26だった。居住区、与圧通路、東補給場の左右6枚を [WebGL で撮影した画像](Checks/Stereo) と比較した明るさの相関係数は0.9797〜0.9864。
5. ローバー、アンテナ、栽培棚、試料搬送室について別時刻の画面を再描画した。時刻0の左目の画像と比べ、RGB のいずれかが10段階を超えて変わった画素は、計6条件で各1,873〜110,966個あった。

[回廊から見た街](Checks/Vulkan/mono_01.png) と [搬送室](Checks/Vulkan/mono_09.png) は単眼の画像。時刻の違いは [6.25秒の回廊](Checks/Vulkan/motion_01_L.png) と [11.3秒の搬送室](Checks/Vulkan/motion_09_L.png) に左眼の画像を添付した。配布用画像のファイル名は見学マップの番号に合わせた。

[Vulkan 検証レイヤーを追加した再実行](Checks/vkvalidation-check.json) でも、測定結果と10枚の抜粋画像はバイト単位で一致した。単眼は Vulkan 1.0、両眼は Vulkan 1.2 を対象にコンパイルした。Khronos の検証レイヤーが報告した検証エラーは0件だった。

### 独立描画を再実行する

配布物を一式展開し、Source に移動する。通常の依存パッケージに加えて Vulkan のローダーと Vulkan 1.2 の shaderOutputLayer・geometryShader を使えるドライバーを用意する。検査時は Debian の mesa-vulkan-drivers 25.0.7 に含まれるソフトウェアドライバーを使用した。CGIncludes とコンパイラーは先の項目と同じものを使う。ドライバーによってピクセルの丸めや画像のハッシュは変わりうる。

```sh
python -m pip install vulkan==1.3.275.1
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
python tests/vulkan_draw.py ../Assets/TerminatorCity --includes PATH_TO_CGINCLUDES --bin PATH_TO_GLSLANG_AND_SPIRV_TOOLS --out working/vulkan
```

## 動く影の確認

[時刻0の展望回廊](Checks/Sun/direct_0000.png) と [6.25秒後の展望回廊](Checks/Sun/direct_0625.png) は、別の試験で影を有効にした画像。Unity データにある太陽光の向きを使い、影を落とす指定の105メッシュについて ShadowCaster で深度を描いた。次に同じ深度画像を ForwardBase の直接投影用の影として与えた。太陽側からの平行投影の幅は84m、高さ42mで、深度比較のずれ補正は40mm。独立試験用の設定で、Unity の影の描画距離やカスケード分割は含まない。

[影の検査結果](Checks/shadow-pass-check.json) では、0秒、6.25秒、23.4秒、73.4秒について、4,096×2,048の影用画像を両軸8画素おきに調べた。別途 Embree で前面ポリゴンに向けて飛ばした光線と比較し、計524,288地点で面への到達の有無が一致した。両方で面が見つかった地点では、深度差が1mm以内だった割合がどの時刻も99.99%以上だった。最初の時刻と別の3時刻を比較すると、影用の深度が1cmを超えて変わった画素は各213,410〜220,396個だった。

同じ構図で影を描かない場合とも比較した。1,280×720の画面で明るさが10段階を超えて下がった画素は各24,829〜49,070個。サンプル画像はこの検査のうち2枚を収録した。再実行は先の手順の `tests/vulkan_draw.py` を `tests/vulkan_sun.py` に、`--out` の値を `working/sun` に替える。Source の requirements.txt にある embreex が必要。
