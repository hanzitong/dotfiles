---
paths:
  - "**/*.py"
---

# Python

Claude は、次の規則で Python を書く。

- ROS 2 のパッケージでは、`ament_flake8` と `ament_pep257` の規則に従う。主な規則は、文字列を一重引用符で囲むこと、1行を 99 字以下にすること、import をファイルの先頭に並べることである。
- Claude がファイルを編集すると、フックが ament_flake8 を走らせ、違反を Claude に知らせる。フックが点検するのは、編集の前に違反のなかったファイルだけである。
- 関数の引数と戻り値に、型ヒントを付ける。
- launch ファイルは、`generate_launch_description()` を持つ `*.launch.py` に書く。launch ファイルの引数は、`DeclareLaunchArgument` で宣言する。
- 解析や作図のスクリプトを、ROS のノードとは別のファイルに書く。スクリプトの依存は、システムの Python に入れず、仮想環境か uv で管理する。
