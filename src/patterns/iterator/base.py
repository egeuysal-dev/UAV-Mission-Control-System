"""
GoF Iterator Kalıbı — Soyut Gezgin (`MissionIterator`) ve Soyut Koleksiyon
(`MissionIterableCollection`) Modülü.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, List, Optional, TypeVar

T = TypeVar("T")


class MissionIterator(Generic[T], ABC):
    """
    GoF Iterator Kalıbı — Iterator (Soyut Gezgin) Sınıfı.

    Koleksiyonun iç veri yapısını (iç içe ağaç, kuyruk veya liste) istemciden
    gizleyerek standart `has_next()`, `next_item()`, `reset()` ve Python'un
    yerleşik `__iter__` / `__next__` protokolünü sunar.
    """

    def __init__(self, items: Sequence[T], policy_name: str) -> None:
        self._items: List[T] = list(items)
        self._policy_name: str = policy_name
        self._cursor: int = 0

    @property
    def policy_name(self) -> str:
        """Aktif gezinti politikasının okunabilir adını döndürür."""
        return self._policy_name

    @property
    def current_index(self) -> int:
        """Bir sonraki okunacak elemanın imleç (cursor) konumunu döndürür."""
        return self._cursor

    @property
    def total_items(self) -> int:
        """Gezilecek toplam eleman sayısını döndürür."""
        return len(self._items)

    def has_next(self) -> bool:
        """Sırada gezilecek eleman kalıp kalmadığını döndürür."""
        return self._cursor < len(self._items)

    def next_item(self) -> T:
        """İmlecin gösterdiği sıradaki elemanı döndürür ve imleci 1 ilerletir."""
        if not self.has_next():
            raise StopIteration(
                f"'{self._policy_name}' gezgini koleksiyonun sonuna ulaştı ({self.total_items} eleman)."
            )
        item = self._items[self._cursor]
        self._cursor += 1
        return item

    def peek_current(self) -> Optional[T]:
        """En son ziyaret edilen elemanı döndürür (henüz başlanmadıysa None)."""
        if self._cursor == 0:
            return None
        return self._items[self._cursor - 1]

    def visited_items(self) -> List[T]:
        """Şu ana kadar ziyaret edilmiş elemanların sırasını döndürür."""
        return list(self._items[: self._cursor])

    def reset(self) -> None:
        """İmleci koleksiyonun başına (0) sıfırlar."""
        self._cursor = 0

    def __iter__(self) -> MissionIterator[T]:
        return self

    def __next__(self) -> T:
        return self.next_item()


class MissionIterableCollection(Generic[T], ABC):
    """
    GoF Iterator Kalıbı — Aggregate / IterableCollection (Soyut Koleksiyon) Sınıfı.

    İstemcinin talep ettiği gezinti moduna (`mode`) göre uygun somut `MissionIterator`
    nesnesini üreten `create_iterator()` fabrika arayüzünü tanımlar.
    """

    @abstractmethod
    def available_modes(self) -> List[str]:
        """Bu koleksiyonun desteklediği gezinti politikası anahtarlarını döndürür."""

    @abstractmethod
    def create_iterator(self, mode: str) -> MissionIterator[T]:
        """Belirtilen gezinti moduna göre yeni bir somut `MissionIterator` oluşturur."""
