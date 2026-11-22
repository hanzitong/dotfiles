---
paths:
  - "**/*.{c,cc,cpp,cxx,h,hh,hpp,hxx,ipp,tpp}"
---

# C++

## 規格と書式

- Claude は、プロジェクトが指定する規格に従う。規格は、CMakeLists.txt の `CMAKE_CXX_STANDARD` か `target_compile_features` に書かれている。ROS 2 Humble の規格は C++17 である。
- ROS 2 のパッケージでは、Claude は ROS 2 の書式に従う。Claude がファイルを編集すると、フックが `ament_uncrustify --reformat` でファイルを整形する。フックが整形するのは、編集の前から書式が整っていたファイルだけである。
- cpplint の規則(ヘッダーガード・include の順序・行長 100)は、フックが直さないので、Claude が自分で守る。

## モダンな書き方

Claude は、効果が高ければモダンな書き方を使う。ここでの効果とは、誤りが減ることか、所有や意図が型に表れることである。

| 書き手の意図 | 使う機能 |
|---|---|
| 所有を表す | `std::unique_ptr`、`std::shared_ptr`、RAII(生の `new` と `delete` は書かない) |
| 値がないことを表す | `std::optional` |
| 複数の型のどれか一つを表す | `std::variant` |
| 列挙を表す | `enum class` |
| コンパイル時の定数を表す | `constexpr` |
| 戻り値を捨てさせない | `[[nodiscard]]` |
| 所有しない参照を渡す | `std::string_view`、`std::span`(C++20) |

## 見慣れない記法には解説を付ける

Claude は、あまり見ない文法・新しい文法・マイナーな記法を使うとき、記法の直前に1〜2行のコメントを書く。コメントには、「記法が何をしているか」と「なぜその記法を選んだか」を書く。対象は次の記法である。

- テンプレートの技法(SFINAE・`if constexpr`・fold 式・concepts と `requires`・可変長テンプレート・CRTP)
- 型を扱う技法(完全転送 `std::forward`・型消去・`std::visit` と overloaded パターン)
- 読み手が戸惑いやすい構文(構造化束縛・初期化キャプチャ `[x = std::move(y)]`・`mutable` なラムダ・即時実行のラムダ)
- C++20 以降の機能(ranges・`<=>`・coroutines・designated initializers)
- 暗黙の規則に頼る式(演算子の優先順位・暗黙の変換・評価の順序)

コメントの例:

```cpp
// std::visit に渡す関数オブジェクトを、ラムダの集まりから作る(overloaded パターン)。
// 型ごとの処理を1か所に並べられ、処理していない型があるとコンパイルが通らない。
template <class... Ts> struct overloaded : Ts... { using Ts::operator()...; };
```

## 制御のコード

- 周期ごとに呼ばれる関数(`update` など)には、メモリの確保・ロックの待ち・例外の送出・標準出力への出力を書かない。Claude は、必要な領域を準備の段階で確保する。
- Claude は、物理量に単位を付け、座標に座標系を付ける。単位と座標系は、名前(`_m`、`_rad`、`_base`)かコメント(`// [N]`)で示す。
- Claude は、入力が有限でない値(NaN・無限大)のときと、周期が 0 以下のときの振る舞いを決め、コードに書く。
