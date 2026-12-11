ard = arduino("/dev/cu.usbmodem14101", "Uno"); %Solo per la prima acquisizione
ECG = zeros(1, 300); %Definizione della lunghezza del vettore ECG

%Ciclo di acquisizione 
t0 = datetime("now"); 
for i=1:length(ECG)
    ECG(i) = readVoltage(ard, "A3"); %Lettura del valore analogico al pin A0 di Arduino
end
t1 = datetime("now");

duration = second(t1)-second(t0); %Durata del tempo di acquisizione
N = length(ECG);
Fs = N/duration; %Calcolo della frequenza di campionamento
t = 0:1/Fs:(N-1)/Fs; %Costruzione del vettore dei tempi
ECG = ECG * (5/1023);

%Filtro notch
w1 = (2*pi*50)/Fs; %Frequenza 
z1 = 1*exp(1i*w1);
z2 = 1*exp(-1i*w1);
p1 = 0.1;
p2 = 0.8;
a = poly([p1 p2]);
b = poly([z1 z2]);
G= polyval(b,1)/polyval(a,1);
b = b/G;
%Filtraggio
ECGn = filter(b,a,ECG);

%Filtro passa alto
w2 = (2*pi*2.9)/Fs;
z1 = 1*exp(1i*w2);
z2 = 1*exp(-1i*w2);
p1 = 0;
p2 = 0.5;
a = poly([p1 p2]);
b = poly([z1 z2]);
G= polyval(b,1)/polyval(a,1);
b = b/G;
%Filtraggio
filtered_ECG1 = filter(b,a,ECGn);
filtered_ECG1 = filtered_ECG1 - mean(filtered_ECG1);

%Filtro passabanda 5-11Hz
w5 = (2*pi*11)/Fs; %Frequenza 
w6 = (2*pi*15)/Fs;
z7 = 1*exp(1i*w5);
z8 = 1*exp(-1i*w5);
z9 = 1*exp(1i*w6);
z10 = 1*exp(-1i*w6);
p3 = 0.1;
p4 = 0.8;
a_1= poly([p3 p3 p3 p4]);
b_1 = poly([z7 z8 z9 z10]);
G_1= polyval(b,1)/polyval(a,1);
b_1 = b_1/G;
%Filtraggio
filtered_ECG2 = filter(b_1,a_1,filtered_ECG1);

%Derivata del segnale
ECGder = diff(filtered_ECG2);
td = t(1:end-1);

%Rettificazione
ECGfin = sqrt((filtered_ECG2).^2);

%Plot
figure
subplot(611)
plot(t(300:1000),ECG(300:1000), 'r');
title('ECG iniziale')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
xlim('tight')
subplot(612)
plot(t(300:1000),ECG(300:1000), 'r');
title('Filtro notch')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
xlim('tight')
subplot(613)
plot(t(300:1000),filtered_ECG1(300:1000), 'r');
title('Filtro passa alto a 2.9Hz')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
xlim('tight')
subplot(614)
plot(t(300:1000),filtered_ECG2(300:1000), 'r');
title('Filtro passa banda centrato in 13Hz')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
xlim('tight')
subplot(615)
plot(td(300:1000),ECGder(300:1000), 'r');
title('Filtro derivativo')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
xlim('tight')
subplot(616)
plot(t(300:1000),ECGfin(300:1000), 'r');
title('Rettificazione')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
xlim('tight')

%Localizzazione dei picchi R
[peaks,locs] = findpeaks(ECGfin, MinPeakHeight = 150);
tpks = locs/Fs;

%Tacogramma
RRinterval = zeros(1,length(peaks)-1);
for i=1:length(RRinterval)
RRinterval(1,i) = tpks(i+1)-tpks(i);
end

%BPM
F = zeros(1,length(RRinterval));
BPM = zeros(1,length(RRinterval));
for i=1:length(RRinterval)
    F(i) = 1/(RRinterval(i)); 
    BPM(i) = F(i)*60; 
end

%Blocco Decisionale
AverageBPM = mean(BPM);
RRStDev = std(RRinterval);
Result = 'Nessuna aritmia identificata';
if AverageBPM > 90 && RRStDev > 0.12
   Result = 'Possibile Fibrillazione Atriale identificata';
end
if AverageBPM > 90 && RRStDev < 0.12
   Result = 'Possibile Tachicardia identificata';
end
if AverageBPM < 60 && RRStDev < 0.12
   Result = 'Possibile Brachicardia identificata';
end

%Output Grafico 
figure("Name",'Elettrocardiogramma', "Position",[150 200 1200 300])
plot(t(50:end),ECG(50:end), "Color", '#dc143c', 'LineWidth', 1.2)
grid on
title('Elettrocardiogramma')
xlabel('Tempo [s]')
ylabel('ECG [mV]')
AvBPM = num2str(AverageBPM);
text(8.7, 200, ['BPM Medio: ' AvBPM], "FontWeight","bold", "FontSize", 11, "Color", '#0000cd')
hold on
stem(tpks, peaks, "Marker","o")

f = msgbox(['Risultato Diagnosi Automatica: ' Result],'Diagnosi Automatica');




