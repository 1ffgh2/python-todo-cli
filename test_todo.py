"""
Day 46 — TODO 应用 pytest 测试
测试覆盖：Task 类 / TodoList 类 / JSON 持久化 / 边界情况
"""

import os
import json
import tempfile
import pytest
from todo import Task, TodoList

# ════════════════════════════════════════════════════
# 夹具：每个测试函数都能用的"工具箱"
# ════════════════════════════════════════════════════


@pytest.fixture
def sample_task():
    """一条普通任务"""
    return Task(1, "买牛奶")


@pytest.fixture
def done_task():
    """一条已完成的任务"""
    t = Task(2, "学Python")
    t.mark_done()
    return t


@pytest.fixture
def empty_todolist():
    """空的任务管理器（用临时文件，测完自动删）"""
    tmp = os.path.join(tempfile.gettempdir(), f"test_todo_{os.getpid()}.json")
    tl = TodoList(tmp)
    yield tl
    # 清理：测试结束后删临时文件
    if os.path.exists(tmp):
        os.remove(tmp)


@pytest.fixture
def filled_todolist(empty_todolist):
    """有 3 条任务的管理器"""
    empty_todolist.add("买牛奶")
    empty_todolist.add("学Python")
    empty_todolist.add("跑步")
    return empty_todolist


# ════════════════════════════════════════════════════
# 一、Task 类测试
# ════════════════════════════════════════════════════


class TestTask:
    """Task 类的单元测试"""

    def test_创建任务_默认未完成(self, sample_task):
        assert sample_task.id == 1
        assert sample_task.title == "买牛奶"
        assert sample_task.done is False  # 新任务 = 未完成
        assert "买牛奶" in str(sample_task)  # __repr__ 有标题

    def test_创建任务_指定完成状态(self):
        t = Task(5, "已完成任务", done=True)
        assert t.done is True

    def test_创建任务_自动填充创建时间(self):
        t = Task(1, "测试")
        assert t.created_at != ""  # 自动填了当前时间

    def test_mark_done_标记完成(self, sample_task):
        sample_task.mark_done()
        assert sample_task.done is True

        # 重复标记也不报错
        sample_task.mark_done()
        assert sample_task.done is True

    def test_to_dict_序列化(self, sample_task):
        d = sample_task.to_dict()
        assert isinstance(d, dict)
        assert d["id"] == 1
        assert d["title"] == "买牛奶"
        assert d["done"] is False
        assert "created_at" in d

    def test_from_dict_反序列化(self, sample_task):
        d = sample_task.to_dict()
        t = Task.from_dict(d)
        assert t.id == sample_task.id
        assert t.title == sample_task.title
        assert t.done == sample_task.done
        assert t.created_at == sample_task.created_at
        # 是新的对象，不是同一个
        assert t is not sample_task

    def test_往返_序列化再反序列化_一致(self, sample_task):
        """to_dict → from_dict 来回转，数据不变"""
        t2 = Task.from_dict(sample_task.to_dict())
        assert t2.id == sample_task.id
        assert t2.title == sample_task.title
        assert t2.done == sample_task.done

    @pytest.mark.parametrize(
        "task_id,title,done",
        [
            (1, "买牛奶", False),
            (99, "重要任务", True),
            (1000, "", False),  # 空标题也可以
        ],
    )
    def test_参数化_多种输入(self, task_id, title, done):
        t = Task(task_id, title, done=done)
        assert t.id == task_id
        assert t.title == title
        assert t.done == done


# ════════════════════════════════════════════════════
# 二、TodoList CRUD 测试
# ════════════════════════════════════════════════════


class TestTodoListCRUD:

    def test_add_添加任务(self, empty_todolist):
        t = empty_todolist.add("看书")
        assert t.id == 1  # 第一条 id=1
        assert t.title == "看书"
        assert empty_todolist.total == 1

    def test_add_连续添加_id自增(self, empty_todolist):
        t1 = empty_todolist.add("A")
        t2 = empty_todolist.add("B")
        t3 = empty_todolist.add("C")
        assert t1.id == 1
        assert t2.id == 2
        assert t3.id == 3
        assert empty_todolist.total == 3

    def test_done_标记完成_存在(self, filled_todolist):
        assert filled_todolist.done(2) is True
        assert filled_todolist.done_count == 1

    def test_done_标记完成_不存在(self, filled_todolist):
        assert filled_todolist.done(999) is False  # 不存在的id
        assert filled_todolist.done_count == 0  # 计数不变

    def test_delete_删除_存在(self, filled_todolist):
        assert filled_todolist.delete(3) is True
        assert filled_todolist.total == 2
        # 确认 #3 没了，剩下的是 #1 和 #2
        ids = [t.id for t in filled_todolist.list_all()]
        assert ids == [1, 2]

    def test_delete_删除_不存在(self, filled_todolist):
        assert filled_todolist.delete(999) is False
        assert filled_todolist.total == 3  # 数量不变

    def test_delete_重复删除_第二次失败(self, filled_todolist):
        assert filled_todolist.delete(1) is True
        assert filled_todolist.delete(1) is False  # 已经删了

    def test_list_all_全量(self, filled_todolist):
        assert filled_todolist.total == 3
        assert len(filled_todolist.list_all()) == 3

    def test_list_done_已完成(self, filled_todolist):
        filled_todolist.done(2)
        done_list = filled_todolist.list_done()
        assert len(done_list) == 1
        assert done_list[0].id == 2

    def test_list_undone_未完成(self, filled_todolist):
        filled_todolist.done(1)
        undone_list = filled_todolist.list_undone()
        assert len(undone_list) == 2
        # 都是未完成的
        assert all(not t.done for t in undone_list)

    def test_空列表_各查询不报错(self, empty_todolist):
        assert empty_todolist.total == 0
        assert empty_todolist.list_all() == []
        assert empty_todolist.list_done() == []
        assert empty_todolist.list_undone() == []


# ════════════════════════════════════════════════════
# 三、排序测试
# ════════════════════════════════════════════════════


class TestSort:

    def test_sort_by_date_正序(self, empty_todolist):
        # 手动指定时间，确保不同（因为自动时间只到分钟）
        t1 = empty_todolist.add("A")
        t1.created_at = "2026-01-01 10:00"
        t2 = empty_todolist.add("B")
        t2.created_at = "2026-06-01 10:00"
        empty_todolist.sort_by_date()
        titles = [t.title for t in empty_todolist.list_all()]
        assert titles == ["A", "B"]  # A 时间早，排前面

    def test_sort_by_date_倒序(self, empty_todolist):
        t1 = empty_todolist.add("A")
        t1.created_at = "2026-01-01 10:00"
        t2 = empty_todolist.add("B")
        t2.created_at = "2026-06-01 10:00"
        empty_todolist.sort_by_date(reverse=True)
        titles = [t.title for t in empty_todolist.list_all()]
        assert titles == ["B", "A"]  # B 时间晚，倒序排前面

    def test_sort_by_title_字母序(self, filled_todolist):
        # filled_todolist: 买牛奶, 学Python, 跑步
        filled_todolist.sort_by_title()
        titles = [t.title for t in filled_todolist.list_all()]
        assert titles == ["买牛奶", "学Python", "跑步"]


# ════════════════════════════════════════════════════
# 四、JSON 持久化测试
# ════════════════════════════════════════════════════


class TestPersistence:

    def test_save_创建文件(self, filled_todolist):
        filled_todolist.save()
        assert os.path.exists(filled_todolist.filepath)

    def test_save_load_往返(self, filled_todolist):
        filled_todolist.save()

        # 新建一个 TodoList 读回来
        tl2 = TodoList(filled_todolist.filepath)
        tl2.load()
        assert tl2.total == filled_todolist.total
        assert tl2.done_count == filled_todolist.done_count
        # 内容一致
        for a, b in zip(filled_todolist.list_all(), tl2.list_all()):
            assert a.title == b.title
            assert a.done == b.done

    def test_load_文件不存在_不报错(self, empty_todolist):
        """如果 JSON 文件不存在，load() 静默返回"""
        empty_todolist.load()  # 不抛异常
        assert empty_todolist.total == 0

    def test_save_中文不转义(self, filled_todolist):
        filled_todolist.save()
        with open(filled_todolist.filepath, "r", encoding="utf-8") as f:
            raw = f.read()
        assert "买牛奶" in raw  # 中文正常显示
        assert "\\u4e70" not in raw  # 不是 Unicode 转义


# ════════════════════════════════════════════════════
# 五、统计属性测试
# ════════════════════════════════════════════════════


class TestStats:

    def test_total_计数(self, filled_todolist):
        assert filled_todolist.total == 3
        filled_todolist.delete(1)
        assert filled_todolist.total == 2

    def test_done_count_完成计数(self, filled_todolist):
        assert filled_todolist.done_count == 0
        filled_todolist.done(1)
        filled_todolist.done(3)
        assert filled_todolist.done_count == 2

    def test_统计属性_只读(self, filled_todolist):
        """total 和 done_count 是 @property，不能赋值"""
        with pytest.raises(AttributeError):
            filled_todolist.total = 999


# ════════════════════════════════════════════════════
# 六、load 后 _next_id 正确恢复
# ════════════════════════════════════════════════════


def test_load后_next_id递增正确(empty_todolist):
    """load 后新增任务 id 接上之前的最大值"""
    empty_todolist.add("旧任务1")  # id=1
    empty_todolist.add("旧任务2")  # id=2
    empty_todolist.save()

    tl2 = TodoList(empty_todolist.filepath)
    tl2.load()
    t = tl2.add("新任务")
    assert t.id == 3  # 接上之前的最大 id+1
