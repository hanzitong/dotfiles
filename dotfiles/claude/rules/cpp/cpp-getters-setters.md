---
paths:
  - "**/*.{cpp,cc,cxx,hpp,hh,hxx,h,ipp,tpp}"
---

# C++ の getter と setter

- getter や setter（private なメンバーを読み書きするだけのメソッド）を使っているコードは、見直しが要るものとして扱う。`~/.claude/rules/no-one-line-functions.md` の例外にもしない。
- 見直すときは、C++ Core Guidelines（https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines ）に従う。
  - C.131: 中身のない getter と setter は避ける。メンバーに守るべき条件がなければ、メンバーを public にする（`struct` にする）。
  - C.2: メンバーに守るべき条件（不変条件）があるときは `class` にして、メンバーを private にする。メンバーが互いに関係なく変わってよいときは `struct` にする。
- Claude がコードを書くときも、getter と setter を作らない。この項は Claude の解釈であり、ユーザーには確かめていない。
