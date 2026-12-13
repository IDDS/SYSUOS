"""Search the course's indexed textbook text. Only server-owned passages can be attached."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
import re

from reading import excerpt
from book_sections import book_sections

# Expand only complete concepts, never individual words in arbitrary questions.
CONCEPTS = """
系统概述|operating system
内核|kernel
系统调用|system call|syscall
用户态与内核态|用户态|内核态|user mode|kernel mode
中断|interrupt
异常|exception
时钟中断|timer interrupt|clock interrupt
进程|process|processes
进程状态|process state
进程创建|process creation|fork
进程间通信|interprocess communication|IPC
管道|pipe
线程|thread|threads
上下文切换|context switch
共享内存|shared memory
调度|CPU 调度|scheduling
调度指标|turnaround time|response time
先来先服务|first come first served|FCFS
短作业优先|shortest job first|SJF
抢占|preemption|preemptive
时间片轮转|轮转调度|round robin|round-robin
多级反馈队列|multilevel feedback queue|MLFQ
同步|synchronization
临界区|critical section
竞态条件|竞争条件|race condition
原子操作|atomic operation
互斥锁|mutex|mutual exclusion
自旋锁|spinlock|spin lock
条件变量|condition variable
阻塞与唤醒|唤醒|wakeup|wake up
信号量|semaphore|semaphores
优先级反转|priority inversion
死锁|deadlock|deadlocks
循环等待|环路等待|circular wait
死锁预防|deadlock prevention
锁顺序|加锁顺序|lock ordering|lock order
资源分配图|resource-allocation graph|resource allocation graph
安全状态|safe state
银行家算法|banker’s algorithm|banker's algorithm|banker
饥饿|starvation
物理内存|physical memory
页框|页帧|page frame
外部碎片|external fragmentation
分页|paging
页表|page table|page tables
TLB|快表|translation lookaside buffer
多级页表|multi-level page table|multilevel page table
虚拟内存|虚存|virtual memory
地址空间|address space
缺页异常|缺页中断|缺页|页访问异常|page fault|page faults|page-fault
按需分页|按需调页|demand paging
写时复制|写入时复制|copy-on-write|copy on write|COW
页面置换|页置换|page replacement
LRU|最近最少使用|least recently used
工作集|working set
抖动|thrashing
脏页|dirty page
存储设备|storage device
磁盘调度|disk scheduling
固态硬盘|solid-state drive|SSD
RAID|磁盘阵列
输入输出|I/O
设备驱动|device driver
DMA|直接内存访问|direct memory access
页缓存|page cache
写回|write-back|writeback
文件系统|file system|filesystem
文件描述符|file descriptor
目录|directory
索引节点|索引结点|inode
硬链接|hard link
崩溃一致性|crash consistency
日志|journaling|logging
典型文件系统|ext4|SFS
访问控制|access control
最小权限|least privilege
虚拟化|virtualization
虚拟机|virtual machine
容器|container
"""
GROUPS = [line.casefold().split("|") for line in CONCEPTS.strip().splitlines()]
SYNONYMS = {word.replace(" ", ""): group for group in GROUPS for word in group}


def terms_for(keyword):
    word = " ".join(keyword.casefold().split())
    return SYNONYMS.get(word.replace(" ", ""), [word])


class BookSearch:
    def __init__(self, rows):
        self.entries = {}
        self.text = {}
        # Cache only the predefined concepts within the lifetime of this index.
        self.concept_search = lru_cache(maxsize=len(GROUPS))(self._search)
        for row in rows:
            if row["category"] != "教材" or "book" in row:
                continue
            identity = [row[k] for k in ("chapter", "file", "page", "text")]
            key = sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()[:24]
            self.entries[key] = row
            self.text[key] = " ".join(excerpt(row)["text"].casefold().split())
        self.sections, self.links = book_sections(self.entries)

    def passage(self, key):
        if key in self.sections:
            return self.sections[key]
        result = {**excerpt(self.entries[key]), "passage_id": key}
        if key in self.links:
            result["section_id"] = self.links[key]
        return result

    def search(self, keyword):
        terms = terms_for(keyword)
        if len(terms)>1:
            return self.concept_search(tuple(terms))
        return self._search(terms)

    def _search(self, terms):
        matches = defaultdict(list)
        # Filter by substring first, then check English word boundaries (process vs processor).
        english = {t: re.compile(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])")
                   for t in terms if t.isascii()}
        for key, text in self.text.items():
            count = sum(len(english[t].findall(text)) if t in english else text.count(t)
                        for t in terms if t in text)
            if not count:
                continue
            row = self.entries[key]
            score = min(count, 5) + min(len(text), 350) / 350
            if re.search(r"\.{4,}|…{3,}", text):
                score *= 0.25
            matches[row["chapter"]].append((score, key))
        groups = []
        for chapter, hits in matches.items():
            hits.sort(key=lambda pair: -pair[0])
            items = []
            seen = set()
            for _, key in hits:
                row = self.entries[key]
                location = (row["file"], row["page"])
                if location in seen:
                    continue
                seen.add(location)
                items.append(self.passage(key))
                if len(items) == 3:
                    break
            groups.append(dict(chapter=chapter, count=len(hits), items=items))
        return dict(terms=terms, groups=groups)
