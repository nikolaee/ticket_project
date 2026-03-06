import segno
import transliterate
def create_qr(payment_id, fio):
    latin_fio = transliterate.translit(fio, "ru", reversed=True)
    str_to_qr = f"{payment_id}|{latin_fio}"
    qrcode = segno.make_qr(str_to_qr)
    qrcode.save(
        f"qr_{payment_id}.png",
        scale=15,
        border=4,
        dark='black',
        light='white'
    )
