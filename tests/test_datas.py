from datetime import UTC

from app.nucleo.datas import agora_utc


def test_datas_sao_criadas_em_utc_com_fuso_explicito():
    data = agora_utc()

    assert data.tzinfo is not None
    assert data.utcoffset() == UTC.utcoffset(data)
