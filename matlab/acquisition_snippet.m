
%ard = arduino("/dev/cu.usbmodem14101", "Uno"); %Solo per la prima acquisizione
ECG = zeros(1, 300); %Definizione della lunghezza del vettore ECG
N = length(ECG);

%Ciclo di acquisizione 
t0 = datetime("now"); 
for i=1:length(ECG)
    ECG(i) = readVoltage(ard, "A0"); %Lettura del valore analogico al pin A0 di Arduino
end
t1 = datetime("now");

duration = second(t1)-second(t0); %Durata del tempo di acquisizione
Fs = N/duration; %Calcolo della frequenza di campionamento

t = 0:1/Fs:(N-1)/Fs; %Costruzione del vettore dei tempi


