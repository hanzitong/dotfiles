---
name: ros2-workflow
description: Claude の対話のないシェルから ROS 2 のワークスペースをビルド、起動、試験、観察し、後始末する作法。colcon build や colcon test を実行するとき、ros2 launch・ros2 run・ros2 topic・ros2 param を使うとき、Gazebo を起動するとき、launch_testing の試験を書くとき、依存を調べるときに使う。
---

# ROS 2 を Claude のシェルから扱う

Claude の Bash は対話できず、コマンドが終わるまで待つ。自分では終わらないコマンドを Claude が前景で実行すると、時間切れまで作業が止まる。

## 環境

- SessionStart フックは、Claude の Bash の `ROS_DOMAIN_ID` と `IGN_PARTITION` / `GZ_PARTITION` を、プロジェクトごとに決まる専用の値に変えている。専用の値は、セッションの最初の文脈とステータス行に出る。Claude は、`echo $ROS_DOMAIN_ID` でも専用の値を確かめられる。
- ユーザーの端末の ROS を見るとき、Claude は、ユーザーに確かめてから、コマンドの前に `ROS_DOMAIN_ID=$CLAUDE_USER_ROS_DOMAIN_ID` を付ける。ユーザーの domain での publish・呼び出し・起動には、フックが承認を求める。
- Claude のシミュレーションをユーザーに見せるときは、Claude は、ユーザーの端末で `export ROS_DOMAIN_ID=<Claude の値>` を設定するよう頼む。Gazebo の画面も見せるときは、`export IGN_PARTITION=<Claude の値>` も設定するよう頼む。
- `~/.bashrc` が他のワークスペースを source していることがある。source 済みのワークスペースは、SessionStart の文脈に出る。依存の解決がおかしいとき、Claude は `printenv AMENT_PREFIX_PATH | tr : '\n'` で、どのワークスペースが環境に入っているかを見る。

## ビルド

- Claude は、`colcon build` をワークスペースの直下で実行する。`src/` の中で実行すると、colcon は実行した場所に build/・install/・log/ を作る。
- Claude は、ビルドの対象を絞る。`--packages-select <pkg>` は指定したパッケージだけをビルドし、`--packages-up-to <pkg>` は依存するパッケージも含めてビルドする。
- ビルドが失敗したとき、Claude は `log/latest_build/<pkg>/stdout_stderr.log` を読む。Claude は、ビルドの出力の全体を会話に流さない。
- `--symlink-install` を使うかどうかは、ワークスペースの既存の流儀に合わせる。途中で切り替えると、新しいビルドの出力が install/ の既存のファイルとぶつかる。
- Claude の環境では、`CMAKE_EXPORT_COMPILE_COMMANDS=ON` が既定である。`colcon build` の後に、フックが各パッケージの compile_commands.json を `build/compile_commands.json` にまとめ、clangd がまとめたファイルを読む。この既定は、新しく作る build ツリーにだけ効く。既存の build ツリーでは、Claude は一度だけ `--cmake-args -DCMAKE_EXPORT_COMPILE_COMMANDS=ON` を付けて構成し直す。

## 試験

- Claude は、`colcon test --packages-select <pkg>` の後に、`colcon test-result --verbose` で合否を見る。`colcon test` は、試験が失敗しても終了コード 0 を返す。`--return-code-on-test-failure` を付けると、`colcon test` は試験の失敗で 0 以外を返す。
- 1つの試験だけを走らせるとき、Claude は、ament_cmake のパッケージには `--ctest-args -R <名前>` を、ament_python のパッケージには `--pytest-args -k <名前>` を付ける。
- Gazebo や複数のノードを起動する試験には、Claude は試験ごとに固有の `ROS_DOMAIN_ID` と `IGN_PARTITION` を与える。与え方は、CMake の `set_tests_properties(<test> PROPERTIES ENVIRONMENT "ROS_DOMAIN_ID=..;IGN_PARTITION=..")` である。固有の値を与えると、並べて走らせた試験どうしの通信が混ざらない。
- `colcon test` は、linter の試験(uncrustify・cpplint・flake8・xmllint)も走らせる。uncrustify の違反は、Claude が `ament_uncrustify --reformat <file>` で直す。

## 起動と観察

- `ros2 launch`・`ros2 run`・`ros2 topic echo`・`ros2 topic hz` は、自分では終わらない。前景で走らせるとき、Claude は終わらせ方を付ける。
  - `timeout -s INT 30 ros2 launch <pkg> <file> gui:=false`(INT で止めると、launch が子のノードに終了を伝える)
  - `ros2 topic echo --once <topic>`
  - `timeout 5 ros2 topic hz <topic>`
- 起動したノードを別のコマンドで観察するとき、Claude は Bash の `run_in_background` でノードを起動し、観察が終わったらノードを止める。
- Claude は、Gazebo を画面なしで起動する(launch の `gui:=false` などの引数)。Claude が画面を出すのは、ユーザーが画面を見たいときだけである。
- `ros2` のコマンドが古い情報を返すとき、Claude はコマンドに `--no-daemon` を付ける。QoS が合わない publisher と subscription の間では、メッセージは黙って届かない。Claude は、`ros2 topic info -v <topic>` で両端の QoS を見る。

## 後始末

- Claude は、このセッションが起動したプロセスだけを止める。Claude は、`~/.claude/bin/claude-procs list` で一覧を見て、`~/.claude/bin/claude-procs stop` で止める。`pkill -f gazebo` のような名前での指定は、ユーザーや他のワークスペースのプロセスも止める。
- Gazebo(Fortress)は、ruby のスクリプトが子プロセスとして起動する。そのため、Claude が launch を止めても、Gazebo の子プロセスが残ることがある。親を失った ROS / Gazebo のプロセスが残っていると、Stop フックが Claude に知らせる。

## 依存

- Claude は、足りない依存を `rosdep check --from-paths src --ignore-src` で調べる。
- 依存を入れるには sudo が要る。Claude は、ユーザーに `! rosdep install --from-paths src --ignore-src -y` の実行を頼む。
- 依存を足すことと替えることは、戻しにくい決定である。`docs/decisions/` のあるプロジェクトでは、Claude は依存を変える前に ADR を提案する。
