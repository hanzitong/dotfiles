---
paths:
  - "**/package.xml"
  - "**/CMakeLists.txt"
  - "**/setup.py"
  - "**/*.launch.py"
  - "**/*.urdf"
  - "**/*.xacro"
  - "**/*.sdf"
---

# ROS 2 のパッケージ

Claude は、次の規則でパッケージの設定を書く。

- 依存を、package.xml と CMakeLists.txt(Python のパッケージでは setup.py)の両方に書き、両方を一致させる。`<depend>` はビルドと実行の両方の依存を表す。`<build_depend>`・`<exec_depend>`・`<test_depend>` は、それぞれ一方の依存を表す。
- 依存を足すことと替えることは、戻しにくい決定である。`docs/decisions/` のあるプロジェクトでは、Claude は、依存を変える前に ADR を提案する。
- launch・config・urdf・worlds などのディレクトリを、`install(DIRECTORY ... DESTINATION share/${PROJECT_NAME})` で install する。install を書き忘れると、ビルドは通るが、`ros2 launch` が launch ファイルを見つけられない。
- ファイルやディレクトリを足したら、Claude は `colcon build` をし直してから起動する。`--symlink-install` でビルドしたワークスペースを除き、install/ の中身はビルドし直すまで古いままである。
- CMakeLists.txt の書き方(`ament_target_dependencies` か `target_link_libraries` か)は、既存の CMakeLists.txt に合わせる。
- URDF・xacro・SDF の値には単位がある(長さは m、角度は rad、質量は kg)。Claude は、慣性を形と質量から計算し、0 や負の値にしない。
