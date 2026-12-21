"""Cross-check the native, ordered staging contract during GGUF replay."""
import ctypes as c

U32, U64, P = c.c_uint32, c.c_uint64, c.c_void_p
ABSENT = 2**64 - 1


class Item(c.Structure):
    _fields_ = [(k, U64) for k in ('bytes', 'resident', 'bank', 'tail')]


class Op(c.Structure):
    _fields_ = ([(k, U64) for k in ('gpu', 'bank', 'bytes', 'ticket')] +
                [(k, U32) for k in ('index', 'rows', 'kind', 'slot')])


class Native:
    def __init__(self, path, names, table, cap, hot, bank, tails, kv):
        lib = self.lib = c.CDLL(str(path.resolve()))
        lib.loyal_stage_create.argtypes = [c.POINTER(Item), U32, U64, U64, U64]
        lib.loyal_stage_create.restype = P
        lib.loyal_stage_next.argtypes = [P, c.POINTER(Op)]
        lib.loyal_stage_begin.argtypes = [P, U32, U32]
        lib.loyal_stage_submit.argtypes = lib.loyal_stage_complete.argtypes = [P, U64]
        lib.loyal_stage_destroy.argtypes = [P]
        items = (Item * len(names))(*(Item(table[n]['bytes'], hot.get(n, ABSENT),
                                            bank.get(n, ABSENT), tails.get(n, (ABSENT,))[0])
                                      for n in names))
        self.handle = lib.loyal_stage_create(items, len(names), kv,
                                             cap['host_bank_bytes'], cap['tile_bytes'])
        if not self.handle:
            raise ValueError('rejected native placement')

    def begin(self, end, rows):
        self.rows = rows
        if self.lib.loyal_stage_begin(self.handle, end-rows, rows):
            raise ValueError('batch refused')

    def check(self, index, gpu, size, kind, bank):
        op = Op()
        if (self.lib.loyal_stage_next(self.handle, c.byref(op)) or
                (op.index, op.gpu, op.bytes, op.rows, op.kind, op.bank) !=
                (index, gpu, size, self.rows, kind, bank if kind == 2 else ABSENT)):
            raise ValueError('native stage disagrees with host at projection %d' % index)
        # One synchronous host reader has just verified the complete payload.
        if (self.lib.loyal_stage_submit(self.handle, op.ticket) or
                self.lib.loyal_stage_complete(self.handle, op.ticket)):
            raise ValueError('invalid native completion')

    def close(self):
        if self.lib.loyal_stage_destroy(self.handle):
            raise ValueError('unfinished native batch')
