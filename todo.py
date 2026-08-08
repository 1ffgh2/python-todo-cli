"""
Day 45 — 阶段一通关项目（上）：命令行 TODO 应用
综合 Day 1-44 所学：OOP + argparse + JSON 持久化
"""

import json
import os
import argparse
from datetime import datetime

# ═══════════════════════════════════════════════════════
# 一、Task 类 — 一条任务
# ═══════════════════════════════════════════════════════


class Task:
    """一条 TODO 任务

    Attributes:
        id: 编号（从1开始自增）
        title: 任务标题
        done: 是否完成
        created_at: 创建时间字符串
    """

    def __init__(
        self, task_id: int, title: str, done: bool = False, created_at: str = ""
    ):
        self.id = task_id
        self.title = title
        self.done = done
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M")

    def mark_done(self):
        """标记为已完成"""
        self.done = True

    def to_dict(self) -> dict:
        """转成字典，准备存 JSON"""
        return {
            "id": self.id,
            "title": self.title,
            "done": self.done,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict):
        """从字典恢复成 Task 对象"""
        return cls(d["id"], d["title"], d["done"], d["created_at"])

    def __repr__(self):
        status = "✅" if self.done else "⬜"
        return f"[{self.id:>3}] {status} {self.title}  ({self.created_at})"


# ═══════════════════════════════════════════════════════
# 二、TodoList 类 — 管理所有任务
# ═══════════════════════════════════════════════════════


class TodoList:
    """任务管理器，负责 CRUD + JSON 持久化

    Examples:
        >>> tl = TodoList("tasks.json")
        >>> tl.add("买牛奶")
        >>> tl.list_all()
        [  1] ⬜ 买牛奶  (2026-08-08 10:30)
        >>> tl.done(1)
        >>> tl.save()
    """

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.tasks: list[Task] = []
        self._next_id = 1

    # ── 持久化 ──

    def load(self):
        """从 JSON 文件加载所有任务"""
        if not os.path.exists(self.filepath):
            return
        with open(self.filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.tasks = [Task.from_dict(d) for d in data]
        if self.tasks:
            self._next_id = max(t.id for t in self.tasks) + 1

    def save(self):
        """把所有任务存到 JSON 文件"""
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(
                [t.to_dict() for t in self.tasks], f, ensure_ascii=False, indent=2
            )

    # ── CRUD ──

    def add(self, title: str) -> Task:
        """添加一条任务，返回新建的 Task"""
        task = Task(self._next_id, title)
        self.tasks.append(task)
        self._next_id += 1
        return task

    def done(self, task_id: int) -> bool:
        """标记任务完成，找不到返回 False"""
        for t in self.tasks:
            if t.id == task_id:
                t.mark_done()
                return True
        return False

    def delete(self, task_id: int) -> bool:
        """删除任务，找不到返回 False"""
        for i, t in enumerate(self.tasks):
            if t.id == task_id:
                self.tasks.pop(i)
                return True
        return False

    # ── 查询 ──

    def list_all(self) -> list[Task]:
        return self.tasks

    def list_undone(self) -> list[Task]:
        return [t for t in self.tasks if not t.done]

    def list_done(self) -> list[Task]:
        return [t for t in self.tasks if t.done]

    # ── 排序 ──

    def sort_by_date(self, reverse: bool = False):
        """按创建时间排序"""
        self.tasks.sort(key=lambda t: t.created_at, reverse=reverse)

    def sort_by_title(self):
        """按标题字母排序"""
        self.tasks.sort(key=lambda t: t.title)

    # ── 统计 ──

    @property
    def total(self) -> int:
        return len(self.tasks)

    @property
    def done_count(self) -> int:
        return sum(1 for t in self.tasks if t.done)


# ═══════════════════════════════════════════════════════
# 三、CLI — argparse 命令行界面
# ═══════════════════════════════════════════════════════

TODO_FILE = os.path.join(os.path.dirname(__file__), "tasks.json")


def main():
    parser = argparse.ArgumentParser(
        description="📋 TODO 管理器 — OOP + JSON 持久化",
        epilog='示例: python todo.py add "买牛奶"',
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # add
    add_p = sub.add_parser("add", help="添加任务")
    add_p.add_argument("title", help="任务标题")

    # list
    list_p = sub.add_parser("list", help="列出任务")
    list_p.add_argument("--done", action="store_true", help="只看已完成的")
    list_p.add_argument("--undone", action="store_true", help="只看未完成的")

    # done
    done_p = sub.add_parser("done", help="标记完成")
    done_p.add_argument("task_id", type=int, help="任务编号")

    # delete
    del_p = sub.add_parser("delete", help="删除任务")
    del_p.add_argument("task_id", type=int, help="任务编号")

    # sort
    sort_p = sub.add_parser("sort", help="排序")
    sort_p.add_argument("by", choices=["date", "title"], help="按日期还是标题排序")
    sort_p.add_argument("--reverse", "-r", action="store_true", help="倒序")

    # stats
    sub.add_parser("stats", help="统计信息")

    args = parser.parse_args()
    todo = TodoList(TODO_FILE)
    todo.load()

    if args.cmd == "add":
        task = todo.add(args.title)
        todo.save()
        print(f"✅ 已添加 #{task.id}: {task.title}")

    elif args.cmd == "list":
        if args.done:
            tasks = todo.list_done()
            label = "已完成"
        elif args.undone:
            tasks = todo.list_undone()
            label = "未完成"
        else:
            tasks = todo.list_all()
            label = "全部"

        print(f"📋 {label}任务（{len(tasks)} 条）")
        if not tasks:
            print("  （空）")
        for t in tasks:
            print(f"  {t}")

    elif args.cmd == "done":
        if todo.done(args.task_id):
            todo.save()
            print(f"☑️ 完成任务 #{args.task_id}")
        else:
            print(f"❌ 找不到任务 #{args.task_id}")

    elif args.cmd == "delete":
        if todo.delete(args.task_id):
            todo.save()
            print(f"🗑️ 已删除任务 #{args.task_id}")
        else:
            print(f"❌ 找不到任务 #{args.task_id}")

    elif args.cmd == "sort":
        if args.by == "date":
            todo.sort_by_date(reverse=args.reverse)
        else:
            todo.sort_by_title()
        todo.save()
        print(f"🔤 已按 {args.by} 排序")

    elif args.cmd == "stats":
        print(f"📊 总计: {todo.total} 条任务")
        print(f"    ✅ 已完成: {todo.done_count}")
        print(f"    ⬜ 未完成: {todo.total - todo.done_count}")


# ═══════════════════════════════════════════════════════
# 自检
# ═══════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # 有命令行参数 → 走正常 CLI
        main()
    else:
        # 没参数 → 跑自检
        print("=" * 50)
        print("  Day 45 — 阶段一通关项目（上）：TODO 应用")
        print("=" * 50)

        import tempfile

        # 用临时文件，不污染真实数据
        tmp = os.path.join(tempfile.gettempdir(), "test_todo.json")
        if os.path.exists(tmp):
            os.remove(tmp)

        tl = TodoList(tmp)
        print("\n── Task 类测试 ──")
        t = Task(1, "测试任务")
        assert t.id == 1
        assert t.title == "测试任务"
        assert t.done is False
        print(f"  {t}")
        t.mark_done()
        assert t.done is True
        print(f"  {t}")
        d = t.to_dict()
        t2 = Task.from_dict(d)
        assert t2.id == 1 and t2.done is True
        print("  ✅ Task 创建/标记/序列化/反序列化 通过")

        print("\n── TodoList CRUD 测试 ──")
        tl.add("买牛奶")
        tl.add("学Python")
        tl.add("跑步")
        assert tl.total == 3
        print(f"  添加3条: total={tl.total}")

        assert tl.done(2) is True
        assert tl.done_count == 1
        print(f"  done #2: done_count={tl.done_count}")

        assert len(tl.list_done()) == 1
        assert len(tl.list_undone()) == 2
        print(f"  list_done={len(tl.list_done())}, list_undone={len(tl.list_undone())}")

        assert tl.delete(3) is True
        assert tl.total == 2
        print(f"  delete #3: total={tl.total}")

        assert tl.done(99) is False
        assert tl.delete(99) is False
        print("  操作不存在id: ✅ 返回False不炸")

        print("\n── JSON 持久化测试 ──")
        tl.save()
        assert os.path.exists(tmp)
        tl2 = TodoList(tmp)
        tl2.load()
        assert tl2.total == 2
        assert tl2.done_count == 1
        print(f"  load后: total={tl2.total}, done_count={tl2.done_count}")

        print("\n── 排序测试 ──")
        tl2.sort_by_date(reverse=True)
        print(f"  按日期倒序: {[t.title for t in tl2.tasks]}")
        tl2.sort_by_title()
        print(f"  按标题: {[t.title for t in tl2.tasks]}")

        os.remove(tmp)
        print(f"\n  🎉 全部自检通过！")
        print(f'  👇 试试: python todo.py add "买牛奶"')
