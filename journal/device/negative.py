"""In-memory corruption checks against the actual integrated study transcripts."""
from zipfile import ZipFile
from tools.record import require
from . import study, replay


def reject(name,fn):
    try:
        fn()
    except ValueError as err:
        print(name,'rejected',err)
        return
    raise RuntimeError('accepted '+name)


def test():
    inputs = study.example(study.suite(study.EXTRA)['optical'])
    ref = study.reference(inputs)
    with ZipFile(study.HERE/'traces.zip') as z:
        fw = z.read('fw/guest.bin')
        def decode(label):
            return replay.decode(z.read('optical-'+label+'-2/trace'),
                                 lambda k:z.read(f'blocks/{k}')).decode()
        serial = decode('s-1-1')
        wired = decode('w-3-0-1')

    def check(text):
        return study.check(text,fw,inputs,ref,True,1,0,1,2)

    def before(text):
        return study.check(text,fw,inputs,ref,False,3,0,1,2)

    def change(text,prefix,index,column,both=True):
        line = [x for x in text.splitlines(keepends=True) if x.startswith(prefix)][index]
        fields = line.split()
        fields[column] = str(int(fields[column]) ^ 1)
        require(text.count(line)==2,'mutation must target one event per restore')
        return text.replace(line,' '.join(fields)+'\n',2 if both else 1)

    check(serial)
    before(wired)
    reject('one altered restore',lambda:check(change(serial,'R ',0,5,False)))
    for name,prefix,index,column in [
            ('initial setting','R ',0,5), ('first probe','R ',1,7),
            ('final probe','R ',-1,7), ('wait','R ',5,8), ('retire cycle','R ',6,2),
            ('prediction','E 2 ',62,2), ('score','E 4 ',0,2),
            ('decision','E 5 ',0,2), ('terminal cycles','Z ',-1,1)]:
        reject(name,lambda:check(change(serial,prefix,index,column)))
    reject('omitted probe',lambda:check(serial.replace(
        next(x for x in serial.splitlines(keepends=True) if x.startswith('R ') and
             x.rstrip().endswith(' 1')), '')))
    reject('missing term operand',lambda:before(change(wired,'R ',1,5)))
    reject('different installed prefix',lambda:study.check(wired,fw,inputs,ref,False,3,1,1,2))
    reject('wrong repeat count',lambda:study.check(serial,fw,inputs,ref,True,1,0,1,3))


if __name__=='__main__':
    test()
