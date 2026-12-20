#!/usr/bin/env python3

def c_to_f(celsius):
    """Converti Celsius in Fahrenheit."""
    return celsius * 9/5 + 32

def f_to_c(fahrenheit):
    """Converti Fahrenheit in Celsius."""
    return (fahrenheit - 32) * 5/9

def c_to_k(celsius):
    """Converti Celsius in Kelvin."""
    return celsius + 273.15

def k_to_c(kelvin):
    """Converti Kelvin in Celsius."""
    return kelvin - 273.15

def converti(valore, da, a):
    """
    Converti una temperatura da un'unità all'altra.
    
    Args:
        valore (float): Il valore della temperatura
        da (str): L'unità di partenza ('C', 'F', 'K')
        a (str): L'unità di destinazione ('C', 'F', 'K')
        
    Returns:
        float: Il valore convertito
        
    Raises:
        ValueError: Se la temperatura è sotto lo zero assoluto o l'unità non è valida
    """
    # Normalizza le unità a maiuscole
    da = da.upper()
    a = a.upper()
    
    # Verifica unità valide
    unita_valida = {'C', 'F', 'K'}
    if da not in unita_valida:
        raise ValueError(f"Unità sconosciuta: {da}")
    if a not in unita_valida:
        raise ValueError(f"Unità sconosciuta: {a}")
    
    # Converte il valore in Celsius come punto di riferimento
    if da == 'C':
        celsius = valore
    elif da == 'F':
        celsius = f_to_c(valore)
    elif da == 'K':
        celsius = k_to_c(valore)
    
    # Verifica che la temperatura non sia sotto lo zero assoluto
    if celsius < -273.15:
        raise ValueError("Temperatura sotto lo zero assoluto")
    
    # Converti da Celsius all'unità di destinazione
    if a == 'C':
        return celsius
    elif a == 'F':
        return c_to_f(celsius)
    elif a == 'K':
        return c_to_k(celsius)

def main():
    """Funzione principale per la gestione della riga di comando."""
    import sys
    
    if len(sys.argv) != 4:
        print("Uso: python conv_temp.py <valore> <da> <a>")
        sys.exit(1)
    
    try:
        valore = float(sys.argv[1])
        da = sys.argv[2]
        a = sys.argv[3]
        
        risultato = converti(valore, da, a)
        print(f"{risultato}")
        
    except ValueError as e:
        print(f"Errore: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()