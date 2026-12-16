"""Bot sygnałowy GPW: wysyła powiadomienia KUP / SPRZEDAJ / CZEKAJ.
Nie składa zleceń i nie łączy się z platformą SIGG."""
import os
import sys
import urllib.request

# Twoje ustawienia
SPOLKI = {
    "ALR.WA": "Alior", "ALE.WA": "Allegro", "BDX.WA": "Budimex",
    "CDR.WA": "CD Projekt", "DNP.WA": "Dino", "EBP.WA": "Erste PL",
    "KTY.WA": "Kety", "KGH.WA": "KGHM", "KRU.WA": "Kruk",
    "LPP.WA": "LPP", "MBK.WA": "mBank", "MDV.WA": "Modivo",
    "PEO.WA": "Pekao", "PCO.WA": "Pepco", "PGE.WA": "PGE",
    "PKN.WA": "Orlen", "PKO.WA": "PKO BP", "PZU.WA": "PZU",
    "TPE.WA": "Tauron", "ZAB.WA": "Zabka",
}
KROTKA = 10   # średnia z ilu sesji (szybka)
DLUGA = 30    # średnia z ilu sesji (wolna)


def sygnal(ceny):
    """Zwraca (sygnał, opis) na podstawie przecięcia dwóch średnich."""
    if len(ceny) < DLUGA + 1:
        return "BRAK DANYCH", "za krótka historia"

    def srednia(n, koniec):
        return sum(ceny[koniec - n:koniec]) / n

    n = len(ceny)
    teraz = srednia(KROTKA, n) - srednia(DLUGA, n)
    wczoraj = srednia(KROTKA, n - 1) - srednia(DLUGA, n - 1)

    if wczoraj <= 0 < teraz:
        return "KUP", "szybka średnia przebiła wolną od dołu"
    if wczoraj >= 0 > teraz:
        return "SPRZEDAJ", "szybka średnia przebiła wolną od góry"
    trend = "trend w górę" if teraz > 0 else "trend w dół" if teraz < 0 else "bez trendu"
    return "CZEKAJ", trend


def pobierz_ceny(symbol):
    import yfinance as yf
    dane = yf.Ticker(symbol).history(period="6mo", interval="1d")["Close"].dropna()
    if dane.empty:
        raise ValueError("brak notowań")
    return list(dane), dane.index[-1].strftime("%d.%m")


def wyslij(tytul, tresc):
    temat = os.environ.get("NTFY_TOPIC")
    print(tytul, tresc, sep="\n")
    if not temat:
        sys.exit("Brak NTFY_TOPIC, powiadomienie nie zostało wysłane.")
    zadanie = urllib.request.Request(
        f"https://ntfy.sh/{temat}",
        data=tresc.encode("utf-8"),
        headers={"Title": tytul},
    )
    urllib.request.urlopen(zadanie, timeout=30)


def main():
    linie, alarm, bledy = [], False, 0
    for symbol, nazwa in SPOLKI.items():
        try:
            ceny, data = pobierz_ceny(symbol)
            co, dlaczego = sygnal(ceny)
            alarm = alarm or co in ("KUP", "SPRZEDAJ")
            linie.append(f"{nazwa}: {co} ({ceny[-1]:.2f} zl, {data}) - {dlaczego}")
        except Exception as e:
            bledy += 1
            linie.append(f"{nazwa}: BLAD - {e}")
    tytul = "GPW: JEST SYGNAL!" if alarm else "GPW: raport dzienny"
    wyslij(tytul, "\n".join(linie))
    if bledy == len(SPOLKI):
        sys.exit("Nie udało się pobrać żadnych notowań.")


if __name__ == "__main__":
    main()
