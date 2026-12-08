"""Read Windows memory/paging counters without changing host configuration."""
import ctypes
import mmap
from ctypes import wintypes as W


class CounterValue(ctypes.Structure):
    _fields_ = [('status', W.DWORD), ('value', ctypes.c_double)]


class Pressure:
    COUNTERS = {
        'pages_input_s': r'\Memory\Pages Input/sec',
        'pages_output_s': r'\Memory\Pages Output/sec',
        'page_reads_s': r'\Memory\Page Reads/sec',
        'page_writes_s': r'\Memory\Page Writes/sec',
        'committed_bytes': r'\Memory\Committed Bytes',
        'commit_limit': r'\Memory\Commit Limit',
        'disk_queue': r'\PhysicalDisk(_Total)\Avg. Disk Queue Length',
        'disk_transfer_seconds': r'\PhysicalDisk(_Total)\Avg. Disk sec/Transfer',
    }

    def __init__(self):
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateMemoryResourceNotification.argtypes = [ctypes.c_int]
        self.kernel.CreateMemoryResourceNotification.restype = W.HANDLE
        self.kernel.QueryMemoryResourceNotification.argtypes = [W.HANDLE, ctypes.POINTER(W.BOOL)]
        self.kernel.QueryMemoryResourceNotification.restype = W.BOOL
        self.kernel.CloseHandle.argtypes = [W.HANDLE]
        self.low_memory = self.kernel.CreateMemoryResourceNotification(0)
        if not self.low_memory:
            raise ctypes.WinError(ctypes.get_last_error())
        self.api = ctypes.WinDLL('pdh.dll')
        self.api.PdhOpenQueryW.argtypes = [W.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(W.HANDLE)]
        self.api.PdhAddEnglishCounterW.argtypes = [W.HANDLE, W.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(W.HANDLE)]
        self.api.PdhCollectQueryData.argtypes = [W.HANDLE]
        self.api.PdhGetFormattedCounterValue.argtypes = [W.HANDLE, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.POINTER(CounterValue)]
        self.api.PdhCloseQuery.argtypes = [W.HANDLE]
        self.query = W.HANDLE()
        self._check(self.api.PdhOpenQueryW(None, 0, ctypes.byref(self.query)))
        self.handles = {}
        for name, path in self.COUNTERS.items():
            h = W.HANDLE()
            self._check(self.api.PdhAddEnglishCounterW(self.query, path, 0, ctypes.byref(h)))
            self.handles[name] = h
        self._check(self.api.PdhCollectQueryData(self.query))

    @staticmethod
    def _check(status):
        if status:
            raise RuntimeError('Windows performance counter error: ' + hex(status & 0xffffffff))

    def sample(self):
        self._check(self.api.PdhCollectQueryData(self.query))
        values = {}
        for name, handle in self.handles.items():
            value = CounterValue()
            code = self.api.PdhGetFormattedCounterValue(handle, 0x200, None, ctypes.byref(value))
            values[name] = value.value if code == 0 and value.status in (0, 1) else None
        values['page_size'] = mmap.PAGESIZE
        low = W.BOOL()
        if not self.kernel.QueryMemoryResourceNotification(self.low_memory, ctypes.byref(low)):
            raise ctypes.WinError(ctypes.get_last_error())
        values['windows_low_memory'] = bool(low.value)
        return values

    def close(self):
        if self.query:
            self.api.PdhCloseQuery(self.query)
            self.query = W.HANDLE()
        if self.low_memory:
            self.kernel.CloseHandle(self.low_memory)
            self.low_memory = None


def sustained_paging(samples, seconds=10):
    """Flag simultaneous heavy page input/output; retain the raw observations."""
    tail = samples[-seconds:]
    if len(tail) < seconds:
        return False
    values = [s.get('pressure', {}) for s in tail]
    if any(v.get('pages_input_s') is None or v.get('pages_output_s') is None for v in values):
        return False
    rate = lambda key: sum(v[key] * v['page_size'] for v in values) / len(values)
    return rate('pages_input_s') > 10 * 2**20 and rate('pages_output_s') > 10 * 2**20
