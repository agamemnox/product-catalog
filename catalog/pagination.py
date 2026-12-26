from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.utils.functional import cached_property


class CappedPaginator(Paginator):
    """
    A paginator that stops at `max_results`.

    Counting every match and reading far-away pages get slow in a large catalog,
    so the count query stops just past the cap and later pages don't exist.
    """

    max_results = 1_000

    @cached_property
    def _count_past_cap(self):
        # Without order_by(), Postgres would calculate the rank of every match.
        return self.object_list.order_by()[: self.max_results + 1].count()

    @cached_property
    def count(self):
        return min(self._count_past_cap, self.max_results)

    @property
    def has_more_results(self):
        return self._count_past_cap > self.max_results

    def get_page(self, number):
        """Return the nearest valid page. (Django's version sends page 0 to the last page.)"""
        try:
            return self.page(number)
        except PageNotAnInteger:
            return self.page(1)
        except EmptyPage:
            return self.page(1 if int(number) < 1 else self.num_pages)
