# ROS 2 の実行時の落とし穴

## QoS

- 信頼性の組み合わせ: best effort の publisher と reliable の subscription は、つながらない。reliable の publisher と best effort の subscription は、つながる。
- 耐久性の組み合わせ: volatile の publisher と transient local の subscription は、つながらない。
- QoS が合わない publisher と subscription がつながらなくても、ROS 2 はエラーを出さない。subscription にメッセージが届かないだけである。ROS 2 は、イベント `Offered incompatible QoS` と `Requested incompatible QoS` を出す。Claude は、`ros2 topic info -v <topic>` で、publisher と subscription の両方の QoS を見る。
- センサーのトピックの多くは、`rclcpp::SensorDataQoS()`(best effort)で配信される。購読するノードも、信頼性を best effort に合わせる。
- `/robot_description` と `/tf_static` は、transient local で配信される。後から起動したノードが最後の値を受け取れるのは、transient local のためである。購読するノードも transient local にしないと、最後の値を受け取れない。

## 時刻

- `use_sim_time` が真のノードは、`/clock` の時刻で動く。`/clock` が届く前は、ノードの `now()` は 0 を返す。
- Humble の `create_wall_timer`・`rclcpp::Rate`・`rclcpp::WallRate` は、壁時計で周期を刻む。シミュレーションの時間で周期を刻むなら、Claude は `rclcpp::create_timer(node, node->get_clock(), period, callback)` を使う。
- Claude は、メッセージの `header.stamp` を、ノードの時計の `now()` で付ける。壁時計の時刻とシミュレーションの時刻が混ざると、tf2 が「extrapolation into the future / past」のエラーを出す。
- tf2 で最新の変換を取るとき、Claude は時刻に `tf2::TimePointZero` を渡す。特定の時刻の変換を取るとき、Claude は `lookupTransform` に待ち時間を与えるか、`canTransform` で変換が取れることを確かめてから取る。

## executor とコールバック

- 既定のコールバックグループは、相互排他である。同じ相互排他のグループに属するコールバックは、MultiThreadedExecutor でも同時には走らない。
- コールバックの中でサービスの応答を同期で待つと(`future.get()`、`spin_until_future_complete`)、応答を処理するコールバックが走れず、ノードが止まる。Claude は、応答を非同期のコールバックで受けるか、クライアントを別のコールバックグループに置いて MultiThreadedExecutor で回す。
- 重い処理(MPC の最適化など)を、制御周期のタイマーと同じ相互排他のグループに置くと、制御周期が乱れる。

## パラメータ

- ノードは、パラメータを使う前に `declare_parameter` で宣言する。ノードが宣言していないパラメータは、launch や YAML で値を渡しても、ノードに読まれない。
- YAML の最上位のキーは、実際のノード名(名前空間を含む)と一致させる。キー `/**:` は、すべてのノードに当たる。
- パラメータの型は、宣言した型に固定される。実数として宣言したパラメータに `10` を渡すと、ROS 2 は `10` を整数として扱い、型の不一致のエラーを出す。Claude は `10.0` と書く。

## 名前と発見

- ROS_DOMAIN_ID が違うノードどうしは、互いを発見しない。Linux で安全に使える ROS_DOMAIN_ID は、0〜101 と 215〜232 である。
- `ros2 topic list` などのコマンドが古い情報を返すときは、ros2 のデーモンが古い情報を持っている。Claude は、`ros2 daemon stop` を実行するか、コマンドに `--no-daemon` を付ける。
- 名前の先頭に `/` があれば、名前は絶対名である。先頭に `/` がなければ、名前はノードの名前空間からの相対名である。Claude は、リマップの漏れを `ros2 node info <node>` で確かめる。
