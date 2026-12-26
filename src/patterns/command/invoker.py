"""
GoF Command Kalıbı — Invoker (Kuyruk, Denetim Kaydı ve Undo/Redo Yöneticisi) Modülü:
`MissionCommandInvoker`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from src.models.command_models import CommandExecutionError, CommandExecutionRecord
from src.patterns.command.base_command import MissionCommand
from src.utils.logger import system_logger


def _utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


class MissionCommandInvoker:
    """
    GoF Command Kalıbı — Invoker (Komut Kuyruğu & Undo/Redo Yöneticisi).

    Komutları sıraya alır (`enqueue`), tek tek veya topluca yürütür (`execute_next`,
    `execute_all_queued`), geri alma (`undo_last`) ve yineleme (`redo_last`)
    yığınlarını yönetir ve zaman damgalı denetim kaydı (`audit_log`) tutar.
    """

    def __init__(self) -> None:
        self._pending_queue: List[MissionCommand] = []
        self._undo_stack: List[MissionCommand] = []
        self._redo_stack: List[MissionCommand] = []
        self._audit_log: List[CommandExecutionRecord] = []

    @property
    def pending_queue(self) -> List[MissionCommand]:
        return list(self._pending_queue)

    @property
    def undo_stack(self) -> List[MissionCommand]:
        return list(self._undo_stack)

    @property
    def redo_stack(self) -> List[MissionCommand]:
        return list(self._redo_stack)

    @property
    def audit_log(self) -> List[CommandExecutionRecord]:
        return list(self._audit_log)

    def enqueue(self, command: MissionCommand) -> None:
        """Yeni bir komutu bekleyen görev kuyruğunun sonuna ekler."""
        if not isinstance(command, MissionCommand):
            raise TypeError("Invoker yalnızca MissionCommand nesnelerini kabul eder.")
        self._pending_queue.append(command)
        system_logger.info("Command", f"Kuyruğa eklendi: {command.name}")

    def remove_from_queue(self, index: int) -> None:
        """Bekleyen kuyruktan belirtilen indeksteki komutu çıkarır."""
        if 0 <= index < len(self._pending_queue):
            removed = self._pending_queue.pop(index)
            system_logger.info("Command", f"Kuyruktan çıkarıldı: {removed.name}")

    def clear_queue(self) -> None:
        """Bekleyen komut kuyruğunu temizler."""
        self._pending_queue.clear()

    def execute_now(self, command: MissionCommand) -> CommandExecutionRecord:
        """Verilen komutu doğrudan yürütür, Undo yığınına ekler ve Redo yığınını temizler."""
        if not isinstance(command, MissionCommand):
            raise TypeError("Invoker yalnızca MissionCommand nesnelerini kabul eder.")
        try:
            detail = command.execute()
            self._undo_stack.append(command)
            self._redo_stack.clear()
            rec = CommandExecutionRecord(
                timestamp_utc=_utc_now_str(),
                action="EXECUTE",
                command_class=command.__class__.__name__,
                command_name=command.name,
                success=True,
                detail=detail,
            )
            self._audit_log.append(rec)
            system_logger.info("Command", f"[EXECUTE] {command.name} -> {detail}")
            return rec
        except Exception as exc:
            rec = CommandExecutionRecord(
                timestamp_utc=_utc_now_str(),
                action="EXECUTE",
                command_class=command.__class__.__name__,
                command_name=command.name,
                success=False,
                detail=str(exc),
            )
            self._audit_log.append(rec)
            system_logger.error("Command", f"[EXECUTE FAILED] {command.name}: {exc}")
            return rec

    def execute_next(self) -> Optional[CommandExecutionRecord]:
        """Bekleyen kuyruktaki sıradaki ilk komutu (FIFO) çıkarıp yürütür."""
        if not self._pending_queue:
            return None
        cmd = self._pending_queue.pop(0)
        return self.execute_now(cmd)

    def execute_all_queued(self) -> List[CommandExecutionRecord]:
        """Kuyruktaki tüm bekleyen komutları sırayla yürütür."""
        results: List[CommandExecutionRecord] = []
        while self._pending_queue:
            rec = self.execute_next()
            if rec is not None:
                results.append(rec)
                if not rec.success:
                    break
        return results

    def undo_last(self) -> CommandExecutionRecord:
        """Son yürütülen komutu (`undo_stack` tepesinden) geri alır ve `redo_stack`'e taşır."""
        if not self._undo_stack:
            raise CommandExecutionError("Geri alınabilecek yürütülmüş komut yok.")
        cmd = self._undo_stack.pop()
        detail = cmd.undo()
        self._redo_stack.append(cmd)
        rec = CommandExecutionRecord(
            timestamp_utc=_utc_now_str(),
            action="UNDO",
            command_class=cmd.__class__.__name__,
            command_name=cmd.name,
            success=True,
            detail=detail,
        )
        self._audit_log.append(rec)
        system_logger.warning("Command", f"[UNDO] {cmd.name} -> {detail}")
        return rec

    def redo_last(self) -> CommandExecutionRecord:
        """Son geri alınan komutu (`redo_stack` tepesinden) yeniden yürütür."""
        if not self._redo_stack:
            raise CommandExecutionError("Yinelenecek (Redo) komut bulunmuyor.")
        cmd = self._redo_stack.pop()
        detail = cmd.execute()
        self._undo_stack.append(cmd)
        rec = CommandExecutionRecord(
            timestamp_utc=_utc_now_str(),
            action="REDO",
            command_class=cmd.__class__.__name__,
            command_name=cmd.name,
            success=True,
            detail=detail,
        )
        self._audit_log.append(rec)
        system_logger.info("Command", f"[REDO] {cmd.name} -> {detail}")
        return rec

    def get_status_summary(self) -> Dict[str, Any]:
        """Arayüz ve nesne denetçisi için komut kuyruğu özet bilgilerini döndürür."""
        return {
            "pending_count": len(self._pending_queue),
            "undo_depth": len(self._undo_stack),
            "redo_depth": len(self._redo_stack),
            "total_audit_records": len(self._audit_log),
            "last_executed": self._undo_stack[-1].name if self._undo_stack else "Yok",
        }
