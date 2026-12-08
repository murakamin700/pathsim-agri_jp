# PathSim-Agri

**PathSim向け作物生育ツールボックス**

PathSim-Agriは、PathSimおよびPathView向けの軽量な作物生育シミュレーション用ツールボックスです。  
日別気象データを用いて、作物の発育、群落の成長、バイオマス生産、収量をシミュレーションするためのモジュール型ブロックを提供します。  
現在の実装は、プロセス指向型のイネ生育モデルを中心としています。

## 概要

PathSim-Agriは、次の用途を目的として設計されています。

- 日別気象データを用いた作物生育シミュレーション
- PathViewによる視覚的なモデル構築
- 再利用可能な作物モデルブロックの提供
- 研究、教育、モデルの試作の支援

本モデルは、次の古典的な作物生育プロセスに沿っています。

- 生育ステージの進行
- 群落の発達
- 放射の受光・吸収
- バイオマスの蓄積
- 収量形成

## ワークフロー

![alt text](docs\images\workflow.png)

標準的な作物生育シミュレーションの流れは次のとおりです。

```text
　　気象情報
      │
      ├────→ 積算気温/生育ステージ 
      │             ↓       　│
      │         葉面積指数  　 │
      │             ↓      　 │
      └──→ 光合成有効放射      │
                    ↓      　 │
         　バイオマス/収量 ────┘
                   
                 
```

### 主な構成要素

| ブロック | 機能 |
|---|---|
| `気象情報` | 日別気象データの読み込み |
| `気温ステージ` | 生育ステージのシミュレーション |
| `葉面積指数` | 葉面積の発達のシミュレーション |
| `有効放射` | 吸収光合成有効放射量（APAR）の計算 |
| `収量` | バイオマスおよび収量形成の計算 |

## 主な機能

- 気象データに基づく作物生育シミュレーション
- 積算温度（GDD）の計算
- 生育ステージ（DVS）の推定
- 葉面積指数（Leaf Area Index: LAI）のシミュレーション
- 吸収光合成有効放射量（Absorbed PAR: APAR）の計算
- バイオマス蓄積の計算
- 収量予測
- モジュール型ブロックアーキテクチャ
- PathViewとの連携
- CSV形式の気象データへの対応

## インストール

### リポジトリのクローン

```bash
git clone https://github.com/murakamin700/pathsim-agri_JP
cd pathsim-agri_jp
```

### 依存パッケージのインストール

```bash
pip install pathsim
pip install -r requirements.txt
```

## クイックスタート Pathviewでpathsim-agri_jp.pyを利用する。 
### 重要事項
カタログで組み込まれたPathSim-Chemライブラリとは異なり、PathSim-Agriはライブラリとして配布しています。
パッケージをインストールした後、ライブラリをツールボックスに読み込んで、農業用ブロックが有効になります。

## PathViewへのPathSim-Agriへの読み込み。
### 方法（推奨): ファイルを読み込む

### PathViewを起動.
![alt text](./docs/images/step%201.png)
### Toolboxを開く:
![alt text](./docs/images/step%20２.png)
### ファイルをツールボックスに追加
![alt text](./docs/images/step%203.png)




## 参考資料

以下のファイルをご参照下さい:
- [tutorial](./docs/tutorial.md)
- [block_reference](./docs/block_reference.md)
- [theory](./docs/theory.md)


### PathViewのモデルを開く


examples/pathview_graph_jp.pvm
```

PathViewでモデルを開き、シミュレーションを実行します。


## モデル構造

発育の流れは次のとおりです。


Weather
   ↓
GDD
   ↓
DVS
   ├─→ LAI
   ├─→ APAR
   └─→ Yield
```

このアーキテクチャは、機能の拡張や教育での利用を容易にするため、意図的に簡潔な構成としています。

## 理論

作物生育モデルは、次の5つのモジュールで構成されています。

### 1. 生育ステージ

積算温度（GDD）に基づいて発育速度を決定します。

```text
気温 → GDD → DVS
```

### 2. 群落の発達

葉面積指数（LAI）を作物の発育ステージの関数として推定します。

### 3. 放射の受光・吸収

吸収光合成有効放射量（APAR）を次の関係から計算します。

```text
日射量 × 光の受光率
```

### 4. バイオマス生産

APARに基づいてバイオマスの蓄積量を推定します。

### 5. 収量

バイオマスと収穫指数の関係から最終収量を算出します。

詳細は、[`docs/theory_jp.md`](docs/theory.md)を参照してください。

## 入力データ

### 気象データファイルの例

ファイル：`examples/met_data_2021s.csv`

```csv
Date,Tmean,SolarRad
2021/4/1,14.5,19.41
2021/4/2,14.8,19.88
```

### 必須変数

| 変数 | 説明 |
|---|---|
| `Date` | 観測日 |
| `Temperature` | 日平均気温 |
| `Solar Radiation` | 日積算日射量 |

## サンプルファイル

```text
examples/
├── met_data_2021s.csv
└── pathview_graph.pvm
```

## ドキュメント

詳細なドキュメントは`docs/`ディレクトリにあります。

```text
docs/
├── tutorial_jp.md
├── theory_jp.md
└── block_reference_jp.md
```

### チュートリアル

初めて利用する方向けの手順形式の入門資料です。

### 理論

モデルの数学的・生物学的背景を説明します。

### ブロックリファレンス

各シミュレーションブロックの詳細な仕様を説明します。

## 検証

本実装は、元のExcel版作物生育モデルと比較して検証しました。  
比較した出力項目は次のとおりです。

- 生育ステージ
- LAI
- APAR
- バイオマス
- 収量

シミュレーション結果が、参照用スプレッドシートの計算結果と整合することを確認しています。

## 引用

研究でPathSim-Agriを利用する場合は、次の文献情報を引用してください。

```text
Murakami, N.
PathSim-Agri: Crop Growth Toolbox for PathSim.
GitHub Repository.
```

GitHubの引用機能に対応するため、`CITATION.cff`ファイルをリポジトリに含めることもできます。

## ライセンス

MIT License  
詳細は、[`LICENSE`](LICENSE)ファイルを参照してください。

## 謝辞

本プロジェクトは、PathSimおよびPathViewを用いた作物生育モデリング、プロセスベース・シミュレーション研究、教育利用を支援するために開発されました。
