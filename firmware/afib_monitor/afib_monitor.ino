//CODICE COMPLETO 
#include <LiquidCrystal.h> //Libreria schermo LCD
#include <ArduinoIoTCloud.h>
#include <Arduino_ConnectionHandler.h>
const char SSID[] = ""; //Nome della rete Wi-Fi utilizzata per la connessione
const char PASS[] = ""; //Password della rete Wi-Fi utilizzata per la connessione
bool diagnosi; //Variabile di controllo da trasmettere al cloud
//Inizializzazione funzione di trasmissione IoT
void initProperties(){
  ArduinoCloud.addProperty(diagnosi, READ, ON_CHANGE, NULL);
}
//Definizione della funzione sigmoide
float sigmoid(float x){
  double y = 1/(1+exp(-x));
  return y;
}
WiFiConnectionHandler ArduinoIoTPreferredConnection(SSID, PASS);
int analogVal;
float val; //Conterrà il valore istantaneo del segnale ECG
float prevVal; //Conterrà l'ultimo valore acquisito in precedenza;
bool inPeak = false; //Gestisce la distanza temporale di individuazione fra i picchi
int peakCount = 0; //Contatore numero di picchi R
float thresholdValue = 150; //Valore di soglia per individuare i picchi
unsigned long startTime;
unsigned long currentRPeakInstant; 
unsigned long previousRPeakInstant;
unsigned long RRinterval; //Intervallo RR in millisecondi
bool havePrevPeak = false; //Il primo picco serve solo come riferimento: il primo intervallo RR si ha dal secondo picco
unsigned long sum = 0; //Somma dei valori degli intervalli RR per calcolare la deviazione standard
unsigned long sum2 = 0; //Quadrato della somma dei valori degli intervalli RR per calcolare la deviazione standard
float mean = 0; //Media degli intervalli RR [ms]
float stDev = 0; //Deviazione standard degli intervalli RR [ms]
float BPM; //Battito cardiaco istantaneo
float sumBPM = 0; //Variabile necessaria a calcolare il battito cardiaco medio
float avgBPM = 0; //Battito cardiaco medio [bpm]
//Impostazione Pin schemrmo LCD
const int rs = 2, en = 3, d4 = 4, d5 = 5, d6 = 6, d7 = 7;
LiquidCrystal lcd(rs, en, d4, d5, d6, d7);
void setup(){
  lcd.begin(16,2); //Avvio comunicazione con schermo LCD
  //Impostazione modalità Pin per connessione a modulo AD8232
  initProperties();
  ArduinoCloud.begin(ArduinoIoTPreferredConnection);
  pinMode(14, OUTPUT); // SDN (Se LOW, spegne il modulo AD8232)
  pinMode(15, INPUT); // LO+ (lead-off detection)
  pinMode(16, INPUT); // LO- (lead-off detection)
  pinMode(A3, INPUT); // OUTPUT (segnale ECG)
  Serial.begin(9600); //Comunicazione Seriale (solo con device connesso con USB al pc)
}
void loop(){  
  while (ArduinoCloud.connected() == 0){ //Verifica lo stato della connessione a Internet prima di procedere con l'acquisizione
    ArduinoCloud.update();
    lcd.setCursor(0,0);
    lcd.print("Nessuna");
    lcd.setCursor(0,1);
    lcd.print("connessione");
    delay(5000);
  }
  lcd.setCursor(0,0);
  lcd.print("Analisi ECG ");
  delay(1000);
  lcd.setCursor(0,1);
  lcd.print("Inizio in: ");
  while (millis()<10000){ //Countdown sullo schermo per iniziare l'acquisizione del segnale
    lcd.setCursor(11,1);
    lcd.print(10-millis()/1000);
  }
  delay(1000);
  lcd.clear();
  delay(1000);
  lcd.setCursor(0,0);
  lcd.print("Acquisizione in");
  lcd.setCursor(0,1);
  lcd.print("corso... ");
  //ACQUISIZIONE DEL SEGNALE
  startTime = millis(); //Fisso l'istante di inizio acquisizione 
  previousRPeakInstant = 0;
  havePrevPeak = false;
  peakCount = 0; sum = 0; sum2 = 0; sumBPM = 0;
  while (millis() - startTime < 60000){
    analogVal = analogRead(A3); //Legge il valore corrente
    val = analogVal; //Fix: il valore letto viene assegnato alla variabile usata per il rilevamento dei picchi
    //Serial.println(val) //Comunicazione Seriale con il pc
    //Contatore dei picchi R
    if((val>thresholdValue) && (val < prevVal) ){
      if (!inPeak){
        inPeak = true; //Aggiorno la variabile per la distanza temporale
        currentRPeakInstant = millis() - startTime; //Calcola l'istante temporale associato al picco
        if (havePrevPeak){
          peakCount++; //Conta gli intervalli RR
          RRinterval = currentRPeakInstant - previousRPeakInstant; //Calcolo l'intervallo RR rispetto al picco precedente [ms]
          //Aggiorno la DEVIAZIONE STANDARD
          sum += RRinterval;
          sum2 += (RRinterval*RRinterval);
          mean = (float)sum/peakCount;
          float variance = (float)sum2/peakCount - mean*mean;
          if (variance < 0) variance = 0; //Evita radici di numeri negativi per errori di arrotondamento
          stDev = sqrt(variance); //Aggiorno la deviazione standard rispetto alla precedente
          //Aggiorno il valore del BATTITO CARDIACO MEDIO
          BPM = 60000.0/RRinterval; //Converto l'intervallo RR (ms) in BPM istantanei
          sumBPM += BPM;
          avgBPM = sumBPM/peakCount; //Aggiorno il valore medio rispetto al precedente
        }
        previousRPeakInstant = currentRPeakInstant; //Aggiorno il valore del picco precedente con quello nuovo
        havePrevPeak = true;
        prevVal = val; //Aggiorno il valore precedente con il valore appena acquisito
      }
    }
    else{
      inPeak = false; //Caso in cui non sia stato identificato un picco
      prevVal = val; //Aggiorno il valore precedente con il valore appena acquisito
    }
  }
  delay(5000);
  lcd.clear();
  delay(1000);
  lcd.setCursor(0,0);
  lcd.print("Elaborazione");
  delay(1000);
  //BLOCCO DECISIONALE
  //Neurone artificiale
  //Il neurone e' stato addestrato con la deviazione standard in secondi e il battito cardiaco diviso per 100
  float stDevSec = stDev/1000.0; //Da ms a s
  float bpmNorm = avgBPM/100.0; //Normalizzazione usata in fase di training
  float a = 94.4558*stDevSec+5.2662*bpmNorm-18;//Combinazione lineare del neurone
  float y = sigmoid(a);//Sigmoide
  if (y>0.5){
    diagnosi = true;//Possibile fibrillazione atriale identificata
  }
  if (y<=0.5){
    diagnosi = false; //Nessuna fibrillazione atriale identificata
  }
  ArduinoCloud.update(); //trasmissione del dato aggiornato sulla diagnosi
  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print("Operazione");
  lcd.setCursor(0,1);
  lcd.print("completata");
  delay(100000);
}