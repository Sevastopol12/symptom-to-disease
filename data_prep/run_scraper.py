from data_src.web_scraper import *

def main():
    df = pd.DataFrame({"Disease": [], "Department":[], "Symptom":[], "Source":[]})

    long_chau = getLC()
    long_chau['src'] = 'LC'
    
    tam_anh = getTA()
    tam_anh['src'] = 'TA'
    
    youmed = getYM()
    youmed['src'] = 'YM'
    
    mlt = getMLT()
    mlt['src'] = 'MLT'
    
    vinmec = getVM()
    vinmec['src'] = 'VM'
    
    phuong_dong = getPD()
    phuong_dong['src'] = 'PD'
    
    dt = getDT()
    dt['src'] = 'DT'
    
    df = pd.concat([long_chau, tam_anh, youmed, mlt, vinmec, phuong_dong, dt], axis=0)
    df.to_csv("temp.csv")

    
if __name__ == "__main__": 
    main()