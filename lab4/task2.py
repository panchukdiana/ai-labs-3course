text = """8. ШАБЛОННІ ФУНКЦІЇ ТА КЛАСИ
Мета: Оволодіння практичними навичками роботи з шаблонними
функціями та класами в мові С++
Теми для попереднього опрацьовування:
− Перевантаження функцій.
− Шаблонні функції та класи.
Теоретичні відомості
Шаблон є функцією (template function) або класом (template class),
реалізованими для одного або декількох типів даних, які не відомі у
момент написання коду. При використанні шаблону, як аргументи йому
явно або неявно передаються конкретні типи даних.
Узагальнена функція (шаблон функції – template function) визначає
універсальну сукупність операцій, застосовних до різних типів даних. Тип
даних, з якими працює функція, передається як параметр. Багато
алгоритмів носять універсальний характер і не залежать від типу даних,
якими вони оперують.
Визначення шаблонної функції виглядає таким чином :
template <class Ттип>
тип_значення <ім'я_функції> (<список_параметрів>)
{
 // Тіло функції
}
Тут параметр Ттип – ім'я типу – задає тип даних, з яким працює
функція. Цей параметр можна використовувати і усередині функції, проте
при створенні конкретної версії узагальненої функції компілятор
автоматично підставить замість нього фактичний тип.
Традиційно узагальнений тип задається за допомогою ключового
слова class, хоча замість нього можна застосовувати ключове слово
typename.
5
Приклад 1. Шаблони функцій. Узагальнена функція, що міняє
місцями дві змінні.
template <class X> // Шаблон функції
 void swapargs(X &a, X &b)
{
 X temp;
 temp = a; a = b; b = temp;
}
int main()
{
 int i=10, j=20;
 double x=10.1, y=23.3;
 char a='q', b='w';
 cout << "Початкові значення i, j: " << i <<' '<< j ;
 cout << "Початкові значення x, y: " << x <<' '<< y ;
 cout << "Початкові значення a, b: " << a <<' '<< b ;

 swapargs (i, j);
 swapargs (x, y);
 swapargs (a, b);

 cout << "Переставлені значення i,j:"<<i<<' ' << j;
 cout << "Переставлені значення x,у:"<<x<<' ' << y;
 cout << "Переставлені значення a,b:"<<a<<' ' << b;
}
Функція з двома узагальненими типами
Використовуючи список, елементи якого розділені комами, можна
визначити декілька узагальнених типів даних в операторі template.
Наприклад, в наступній програмі створюється шаблонна функція, що
має два узагальнених типа.
template <class typel, class type2>
void myfunc(typel x, type2 y)
{
 cout << x << " " << y << '\n';
}
6
int main()
{
 myfunc(10, "Hello");
 myfunc(98.6, 19L);
}
Шаблонна функція може бути перевантажена іншим шаблоном або
нешаблонною функцією з таким же ім'ям, але з іншим набором параметрів.
// Шаблон для порівняння
template <class A>
A _min_ (const A &x, const A &y)
{
 return x < y ? x : y;
}
// Нешаблонна функція для порівняння рядків
int _min_ (const char* x, const char* y)
{
 return strcmp(x, y);
}
int main ( )
{
 cout << _min_(3, 4) << endl;
 cout << _min_(3.2, 0.4) << endl;
 cout << _min_("66", "55555") << endl; // 1
 cout << _min_("55555", "66") << endl; //-1
 cout << _min_("51666", "55555") << endl; //-1
}
Шаблони класів. Узагальнені класи корисні, якщо логіка класу не
залежить від типу даних. Оголошення узагальненого класу має наступний
вигляд :
template <class Ттип>
 class <ім'я_класу>
{
 ......
};
7
Тут параметр Ттип задає тип даних, який уточнюється при створенні
екземпляра класу. При необхідності можна визначити декілька
узагальнених типів, використовуючи список імен, розділених комою.
Конкретний екземпляр узагальненого класу створюється за
допомогою наступної синтаксичної конструкції :
 < ім'я_класу > <тип> <ім'я_об'єкту>;
Тут параметр <тип> задає тип даних, якими оперує клас. Функціїчлени узагальненого класу автоматично стають узагальненими. Для їх
оголошення не обов'язково використовувати ключове слово template.
Приклад 2. Шаблони класів.
template <class T>
class A
{
 T x;
 public:
 A() :x(0) {}
 A(T a) :x(a) {}
 void show() {
 cout << x << endl;
 }
};
int main ( )
{
 A <int> ob;
 ob.show();

 A <char> ob1(5);
 ob1.show();
}
Приклад 3. Шаблони класів. Використання двох узагальнених типів
даних.
template <class Type1, class Type2>
class myclass
{
 Type1 i;
8
 Type2 j;
 public:
 myclass(Type1 a, Type2 b)
 {
i = a; j = b;
 }
 void show(){
cout << i << ' ' << j << '\n';
 }
};
int main()
{
 myclass <int, double> ob1(10, 0.23);
 myclass <char, string> ob2('X',"Шаблоны");
 ob1.show(); // Виводимо ціле і дійсне число
 ob2.show(); // Виводимо символ і рядок
}
Приклад 4. Використання класу виключення і шаблонних функцій.
Створити клас, що містить масив з елементів різних типів. Перевантажити
оператор [ ] для перевірки виходу індексу масиву за межі діапазону.
Забезпечити можливість ініціалізації і друку масиву у функції main() через
перевантаження [ ].
Використовувати механізм обробки виняткових ситуацій і роздільну
компіляцію.
// Header.h
#include <string>
using namespace std;
#define n 6
class myException
{
 string errMsg;
 public:
 myException(string s);
 string what();
};
9
template <class T>
class AR
{
 T *mas;
 public:
 AR();
 ~AR();
 T & operator[](int i);
};
//Source.cpp
#include "Header.h"
#include <iostream>
using namespace std;
myException::myException(string s) {
 errMsg = s;
}
string myException::what(){
 return errMsg;
}
template AR <int>; // явне оголошення шаблонів
template AR <float>;
// Або треба оголошувати для кожної функції для
// певного типу
// template AR<int>::AR();
// template AR<int>::~AR();
// template int& AR<int>::operator[](int i);
 // template AR<float>::AR();
// template AR<float>::~AR();
// template int& AR<float>::operator[](int i);
template <class T> AR<T>::AR()
{
 mas = new T[n];
for (int i = 0; i < n; i++) {
10
mas[i] = (T)(i*1.1);
// або mas[i] = static_cast<T>(i * 1.1);
}
}
template <class T> AR<T>::~AR()
{
delete[]mas;
}
template <class T>
T & AR<T>::operator[](int i)
{
 if (i < 0 || i >= n)
 throw myException("Error []");
 else
 return mas[i];
}
//main.cpp
#include "Header.h"
#include <iostream>
using namespace std;
int main()
{
try
{
AR <int> ob;
for (int i = 0; i < n; i++) //n = 6
 cout << ob[i] << " ";
cout << endl;
 for (int i = 0; i < n+2; i++){
 ob[i] = i * 10;
 cout << ob[i] << " ";
}
}
11
catch (myException e) {
 cout << e.what()<<endl;
}
cout << endl;

try
{
 AR <float> ob1;
 for (int i = 0; i < n; i++)
 cout << ob1[i] << " ";
 cout << endl;
 for (int i = -100; i < n; i++) {
 ob1[i] = i * 10;
 cout << ob1[i] << " ";
 }
}
catch (myException e) {
 cout << e.what() << endl;
}
} //main
Задачі
Загальні умови
Кожне завдання містить """

chunk_size = 1500 
overlap = 200      # перекриття
step = chunk_size - overlap

chunks_sliding = []
for i in range(0, len(text), step):
    chunk = text[i:i + chunk_size]
    chunks_sliding.append(chunk)
    if i + chunk_size >= len(text):
        break

print(f"Отримано фрагментів зі sliding window: {len(chunks_sliding)}\n")

for idx, chunk in enumerate(chunks_sliding, 1):
    print(f" SLIDING CHUNK {idx}")
    print(chunk)
    print("\n" + "="*30 + "\n")