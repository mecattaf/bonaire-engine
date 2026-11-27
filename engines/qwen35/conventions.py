"""Qwen35 import conventions, fixed before graph integration.

No model inference is claimed here. These helpers guard the known numerical
traps and express a single import permutation shared by all V-related state.
"""
import math

V_ORDER_ROLES=('v','z','alpha','beta','A','dt','conv','state','out')


def tiled_to_grouped_indices(key_heads,value_heads,head_width=1):
    if key_heads<=0 or value_heads%key_heads or head_width<=0:
        raise ValueError('invalid DeltaNet head shape')
    rep=value_heads//key_heads
    return [(r*key_heads+k)*head_width+d for k in range(key_heads)
            for r in range(rep) for d in range(head_width)]


def import_v_order(values,key_heads,value_heads,head_width=1,*,already_grouped=False):
    if already_grouped:
        raise ValueError('V head permutation must be applied exactly once')
    indices=tiled_to_grouped_indices(key_heads,value_heads,head_width)
    if len(values)!=len(indices):raise ValueError('V head payload shape mismatch')
    return [values[i] for i in indices]


def l2_prism(values,epsilon):
    if epsilon<=0:raise ValueError('positive L2 epsilon required')
    denominator=max(math.sqrt(math.fsum(x*x for x in values)),epsilon)
    return [x/denominator for x in values]


def validate_conventions(conventions):
    if conventions.get('norm_weights')!='already_1_plus_w':
        raise ValueError('published norm weights must not be folded twice')
    if conventions.get('ssm_a')!='already_negative_exp':
        raise ValueError('published ssm_a must not be exponentiated twice')
    if conventions.get('sign_placement') not in ('fwht_prologue','none'):
        raise ValueError('default contract applies signs in FWHT, preserves unsigned F32 gates')
    if conventions.get('alpha_beta_input')!='unsigned_unrotated_norm':
        raise ValueError('alpha/beta must read unsigned unrotated norm output')
    if conventions.get('l2_norm')!='one_over_max_sqrt_eps':
        raise ValueError('Prism L2 epsilon semantics required')
    if tuple(conventions.get('v_order_roles',()))!=V_ORDER_ROLES:
        raise ValueError('all V-related projections/state must share import permutation')
    return True
