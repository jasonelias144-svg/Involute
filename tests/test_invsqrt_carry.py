import hashlib

from tools.check_terminal_borrow import gadget_check
from vqcc import invsqrt_carry


def test_terminal_phase_for_every_gadget_input_and_measurement_branch():
    gadget_check()


def test_full_generator_reproduces_the_audited_circuit():
    circuit = invsqrt_carry.build()
    assert circuit.registers == [("x", list(range(22)))]
    assert circuit.num_qubits == 115
    encoded = circuit.to_kmx().encode("ascii")
    assert hashlib.sha256(encoded).hexdigest() == "bb8b88af79b64de4dce5f4b48aa6752969881f2077c876ecc568c7dc0b0e2922"
